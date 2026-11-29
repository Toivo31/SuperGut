"""Simulation engine: state, stocks -> x mapping, and the monthly loop.

Loop per round t:
 1 compute x_t from stocks + permanent modifiers     5 scenario generator LLM -> 3-6 scenarios
 2 solve Nash prices per market, profits            6 effect evaluator LLM -> effects per scenario
 3 update stocks (cash, customers, capacity, R&D)   7 decision model -> probabilities
 4 firm LLMs -> private strategic moves             8 apply sampled scenario (or EV) -> effects land in t+1
"""
import copy
import warnings
import datetime as dt
import json
import math
import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.optimize import brentq

from . import agents
from . import dm as dmmod
from . import control as ctlmod
from . import shocks
from .decision import make_decision_model, validate_response
from .effects import EXO_TARGETS, X_TARGETS, combine
from .events import EventPool
from .config import load_config
from .llm import LLMClient
from .market import calibrate_symmetric, solve_market

X_NAMES = ["marginal_cost", "appeal", "capacity", "market_access", "fixed_cost", "wildcard"]


def monthly(rate_yr):
    """Convert an annual rate (depreciation, churn, discount) to a monthly one."""
    return 1.0 - (1.0 - rate_yr) ** (1 / 12) if rate_yr < 1 else rate_yr / 12


def r_monthly(rate_yr):
    return (1.0 + rate_yr) ** (1 / 12) - 1.0


class Simulation:
    def __init__(self, cfg, run_id=None, decision_model=None):
        self.cfg = cfg
        self.rng = np.random.default_rng(cfg["seed"])
        self.run_id = run_id or dt.datetime.now(dt.timezone.utc).strftime("run_%Y%m%dT%H%M%S")
        self.out_dir = os.path.join(cfg["output_dir"], self.run_id)
        legacy_mock = agents.mock_fn_factory(np.random.default_rng(cfg["seed"]), cfg["seed"])
        self.dm_on = bool(cfg.get("dm", {}).get("enabled"))
        if not self.dm_on and not cfg.get("llm", {}).get("mock"):
            warnings.warn("dungeon master is OFF (dm.enabled false): moves are not priced, effects come straight "
                          "from the evaluator LLM. Use configs/dm_dynamics.json or --dm.", stacklevel=2)
        if self.dm_on:
            mock = lambda role, user: dmmod.mock_dm(role, user, cfg["seed"])   # noqa: E731
            strat = cfg["strategy"]
            for k in ("decision_model", "decision_model_fallback"):     # uniform stub -> code priors
                if strat.get(k) == "uniform":
                    strat[k] = cfg["dm"]["decision_model_when_uniform"]
        else:
            mock = legacy_mock
        self.llm = LLMClient(cfg["llm"], mock_fn=mock)
        if decision_model is not None and cfg["strategy"].get("decision_model_enabled", True):
            self.dm, self.dm_fallback = decision_model, make_decision_model(
                {**cfg["strategy"], "decision_model_enabled": False}, cfg["seed"])[1]
        else:
            self.dm, self.dm_fallback = make_decision_model(cfg["strategy"], cfg["seed"])
        self.firm_ids = [f"F{i + 1}" for i in range(cfg["n_firms"])]
        self.market_ids = [m["market_id"] for m in cfg["markets"]]
        self.history = []
        self._calibrate()
        self._init_state()
        self.gm = dmmod.DungeonMaster(self) if self.dm_on else None
        self.events = EventPool(self) if self.dm_on and cfg["dm"].get("dynamics", {}).get("events") else None
        cc = cfg.get("control") or {}
        self.ctl = (ctlmod.Controller(cc, self.out_dir, self.firm_ids, self.market_ids, self.dm_on,
                                      limits=cfg["strategy"]["limits"],
                                      revenue=cfg["base_firm"]["equipment_revenue_per_month"],
                                      rounds_total=cfg["rounds"]) if cc.get("enabled") else None)

    # ------------------------------------------------------------ calibration
    def _calibrate(self):
        c, b, d = self.cfg, self.cfg["base_firm"], self.cfg["demand"]
        n, nm = c["n_firms"], len(c["markets"])
        rev_m = b["equipment_revenue_per_month"] / nm         # base equipment revenue per firm per market
        kap, rho = c["capacity_curve"]["kappa"], c["capacity_curve"]["rho"]
        cal = lambda s, v=False: calibrate_symmetric(n, d["share_per_firm"], rev_m, b["target_utilisation"], s, kap, rho,
                                            weight=b["market_access"], solver=c["solver"], verify=v)
        if d["sigma"] is None:   # pick sigma so the Nash gross margin equals the data margin
            sigma = brentq(lambda s: cal(s)["gross_margin"] - b["equipment_gross_margin"], *d["sigma_bounds"], xtol=1e-4)
        else:
            sigma = float(d["sigma"])
        base = cal(sigma, True)
        st = c["stocks"]
        total_rev = b["total_revenue_per_month"]
        gross_total = b["equipment_gross_margin"] * b["equipment_revenue_per_month"] + b["service_gross_profit_per_month"]
        F_total = gross_total - b["operating_margin_target"] * total_rev
        rd_spend = b["rd_intensity"] * total_rev
        R0 = rd_spend / monthly(st["knowledge_depreciation_yr"])
        B0 = base["q0"] / monthly(st["customer_churn_yr"])            # steady-state customer base per market
        self.cal = {
            "sigma": sigma, "sigma_source": "calibrated to data margin" if d["sigma"] is None else "config",
            "E0": base["E"], "A0": base["A0"], "p0": base["p0"], "q0": base["q0"], "K0": base["K0"],
            "c0": 1.0, "appeal0": 1.0, "access0": b["market_access"],
            "R0": R0, "rd_spend0": rd_spend, "B0": B0,
            "F0_per_market": F_total / nm,
            "service_rate": b["service_gross_profit_per_month"] / nm / B0,   # EUR m per unit of base per month
            "capex_per_unit": st["capex_months_of_base_cost"] * 1.0,
            "base_gross_margin": base["gross_margin"],
            "base_equipment_revenue_per_market": rev_m,
            "nash_check": base["check"],
        }

    def _init_state(self):
        c, cal, b = self.cfg, self.cal, self.cfg["base_firm"]
        exo = {}
        for m in c["markets"]:
            e = {k: copy.deepcopy(v) for k, v in m.items() if k not in ("market_id", "name")}
            e["name"] = m.get("name", m["market_id"])
            e["expenditure"] = e.pop("expenditure_per_month") or cal["E0"]
            e["outside_option_weight"] = e["outside_option_weight"] or cal["A0"]
            e["tariff_pct"] = {f: float(e["tariff_pct"].get(f, 0.0)) for f in self.firm_ids}
            e["fx_exposure"] = {f: float(e["fx_exposure"].get(f, 0.0)) for f in self.firm_ids}
            e["fx_base"] = e["fx_usd_per_eur"]
            exo[m["market_id"]] = e
        firms = {}
        for f in self.firm_ids:
            firms[f] = {
                "stocks": {
                    "capacity": {m: cal["K0"] for m in self.market_ids},
                    "capacity_pipeline": [],
                    "knowledge": cal["R0"],
                    "knowledge_pipeline": [],
                    "customer_base": {m: cal["B0"] for m in self.market_ids},
                    "cash": b["cash_months_of_revenue"] * b["total_revenue_per_month"],
                },
                "modifiers": {m: {x: {"mul": 1.0, "add": 0.0} for x in X_TARGETS} for m in self.market_ids},
                "pending_wildcard": [],      # one-off money due next round: {"round","amount","label"}
                "scheduled": [],             # DM: delayed input changes {"round","kind","market","value"}
                "moves": [],                 # [{"round","move","rationale"}]
                "npv": 0.0,
            }
        self.state = {"round": 0, "exogenous": exo, "firms": firms, "exogenous_log": [], "last_results": None}

    # ------------------------------------------------------------ stocks -> x
    def compute_x(self, f, m, stocks=None, mods=None):
        cal, st = self.cal, self.cfg["stocks"]
        F = self.state["firms"][f]
        stocks = stocks or F["stocks"]
        mods = mods or F["modifiers"][m]
        rr = max(stocks["knowledge"], 1e-9) / cal["R0"]
        x = {
            "marginal_cost": cal["c0"] * rr ** (-st["knowledge_elasticity_mc"]),
            "appeal": cal["appeal0"] * rr ** st["knowledge_elasticity_appeal"],
            "capacity": stocks["capacity"][m],
            "market_access": min(1.0, cal["access0"] * (max(stocks["customer_base"][m], 1e-9) / cal["B0"])
                                 ** st["customer_access_elasticity"]),
            "fixed_cost": cal["F0_per_market"],
        }
        for k in X_TARGETS:
            x[k] = x[k] * mods[k]["mul"] + mods[k]["add"]
        x["marginal_cost"] = max(x["marginal_cost"], 1e-3)
        x["appeal"] = max(x["appeal"], 0.0)
        x["capacity"] = max(x["capacity"], 1e-6)
        x["market_access"] = min(max(x["market_access"], 0.0), 1.0)
        return x

    def wildcard_now(self, f, t):
        """x6 for round t: per-period service income + interest on cash + one-offs due now."""
        F, cal = self.state["firms"][f], self.cal
        service = sum(cal["service_rate"] * F["stocks"]["customer_base"][m] for m in self.market_ids)
        r = np.mean([self.state["exogenous"][m]["interest_rate_pct_yr"] for m in self.market_ids]) / 100
        interest = r / 12 * max(F["stocks"]["cash"], 0.0)
        oneoffs = [w for w in F["pending_wildcard"] if w["round"] == t]
        return {"service_income": service, "interest": interest,
                "one_offs": oneoffs, "total": service + interest + sum(w["amount"] for w in oneoffs)}

    def recent_growth(self, f, window=12):
        """Annualised growth of the firm's quantity over up to the last `window` rounds (0 with < 3 rounds)."""
        h = self.history[-window:]
        if len(h) < 3:
            return 0.0
        i = self.firm_ids.index(f)
        q0 = sum(h[0]["markets"][m]["quantities"][i] for m in self.market_ids)
        q1 = sum(h[-1]["markets"][m]["quantities"][i] for m in self.market_ids)
        k = len(h) - 1
        return (q1 / q0) ** (12 / k) - 1 if q0 > 0 else 0.0

    def market_inputs(self, m, xs):
        e = self.state["exogenous"][m]
        c = [xs[f][m]["marginal_cost"] * e["input_cost_index"] * (1 + e["tariff_pct"][f] / 100)
             * (e["fx_usd_per_eur"] / e["fx_base"]) ** e["fx_exposure"][f] for f in self.firm_ids]
        w = [xs[f][m]["appeal"] * xs[f][m]["market_access"] for f in self.firm_ids]
        K = [xs[f][m]["capacity"] for f in self.firm_ids]
        return {"c": c, "w": w, "K": K, "E": e["expenditure"], "A0": e["outside_option_weight"]}

    def solve_all(self, xs, p_start=None, tol=None):
        cc, sv = self.cfg["capacity_curve"], self.cfg["solver"]
        out = {}
        for m in self.market_ids:
            inp = self.market_inputs(m, xs)
            res = solve_market(inp, self.cal["sigma"], cc["kappa"], cc["rho"], damping=sv["damping"],
                               tol=tol or sv["tol"], max_iter=sv["max_iter"], upper_mult=sv["price_upper_mult"],
                               p_start=(p_start or {}).get(m))
            res["effective_unit_cost"] = inp["c"]
            res["demand_weight"] = inp["w"]
            out[m] = res
        return out

    # ------------------------------------------------------------ views for LLMs and decision model
    def public_view(self, t):
        lr = self.state["last_results"]
        return {
            "round": t,
            "markets": {m: {"expenditure_per_month": round(self.state["exogenous"][m]["expenditure"], 2),
                            "growth_pct_yr": self.state["exogenous"][m]["growth_pct_yr"],
                            "prices": dict(zip(self.firm_ids, map(lambda v: round(v, 4), lr["markets"][m]["prices"]))),
                            "shares": dict(zip(self.firm_ids, map(lambda v: round(v, 4), lr["markets"][m]["shares"]))),
                            "tariff_pct": self.state["exogenous"][m]["tariff_pct"]}
                        for m in self.market_ids},
            "previous_round_moves": {f: (self.state["firms"][f]["moves"][-1]["move"]
                                         if self.state["firms"][f]["moves"] else None) for f in self.firm_ids},
        } | ({"news": self.ctl.headlines(t)} if self.ctl and self.ctl.headlines(t) else {})

    def private_view(self, f):
        F, lr = self.state["firms"][f], self.state["last_results"]
        s = F["stocks"]
        return {"firm_id": f, "cash": round(s["cash"], 2),
                "stocks": {"capacity": {m: round(v, 3) for m, v in s["capacity"].items()},
                           "knowledge": round(s["knowledge"], 2),
                           "customer_base": {m: round(v, 1) for m, v in s["customer_base"].items()},
                           "capacity_in_pipeline": round(sum(p["units"] for p in s["capacity_pipeline"]), 3),
                           "knowledge_in_pipeline": round(sum(p["amount"] for p in s["knowledge_pipeline"]), 2)},
                "x": {m: {k: round(v, 4) for k, v in lr["x"][f][m].items()} for m in self.market_ids},
                "last_profit": round(lr["profit"][f]["total"], 3),
                "my_recent_moves": self._recent_outcomes(f),
                "utilisation": {m: round(lr["markets"][m]["utilisation"][self.firm_ids.index(f)], 3)
                                for m in self.market_ids}}

    def _recent_outcomes(self, f, n=3):
        """The firm's own last n moves and how each turned out in the scenario that happened (its own view)."""
        out = []
        for r in self.history[-n:]:
            ch = next((s for s in r.get("scenarios", []) if s["scenario_id"] == r.get("chosen_scenario")), None)
            out.append({"round": r["round"], "move": (r.get("moves", {}).get(f) or {}).get("move"),
                        "outcome": (ch or {}).get("tags", {}).get(f) if ch else None,
                        "profit_after": round(r["profit"][f]["total"], 3) if r.get("profit") else None})
        return out

    def full_state(self, t):
        """Everything: what the generator, evaluator and decision model see."""
        lr = self.state["last_results"]
        return {
            "round": t, "firm_ids": self.firm_ids, "market_ids": self.market_ids,
            "exogenous": {m: {k: v for k, v in e.items() if k != "fx_base"} for m, e in self.state["exogenous"].items()},
            "markets": {m: {k: lr["markets"][m][k] for k in ("prices", "quantities", "shares", "revenue",
                                                              "gross_profit", "utilisation", "outside_share")}
                        for m in self.market_ids},
            "firms": {f: {**self.private_view(f), "profit_breakdown": lr["profit"][f],
                          "npv_to_date": self.state["firms"][f]["npv"]} for f in self.firm_ids},
            "parameters": {"sigma": self.cal["sigma"], "discount_rate_yr": self.cfg["strategy"]["discount_rate_yr"],
                           "round_length": "month"},
        }

    # ------------------------------------------------------------ the round
    def step(self):
        t = self.state["round"] + 1
        self.state["round"] = t
        n_calls0 = self._n_calls0 = len(self.llm.calls)   # this round's LLM calls are self.llm.calls[n_calls0:]
        if self.ctl:   # control point 1: undo expired temporary shocks, then shocks that hit this round's prices
            shocks.undo_temps(self, t)
            self._ctl_apply(t, self.ctl.point(self, t, "round_start"), "round_start")
        rec = {"round": t, "run_id": self.run_id,
               "exogenous": copy.deepcopy(self.state["exogenous"])}   # market conditions during this round

        # 1-2: x, prices, profits
        xs = {f: {m: self.compute_x(f, m) for m in self.market_ids} for f in self.firm_ids}
        wild = {f: self.wildcard_now(f, t) for f in self.firm_ids}
        for f in self.firm_ids:
            for m in self.market_ids:   # x6 reported per firm; assigned to the first market for display
                xs[f][m]["wildcard"] = wild[f]["total"] if m == self.market_ids[0] else 0.0
        mk = self.solve_all(xs)
        profit = {}
        disc = r_monthly(self.cfg["strategy"]["discount_rate_yr"])
        for i, f in enumerate(self.firm_ids):
            gp = sum(mk[m]["gross_profit"][i] for m in self.market_ids)
            fc = sum(xs[f][m]["fixed_cost"] for m in self.market_ids)
            tot = gp - fc + wild[f]["total"]
            profit[f] = {"gross_profit": gp, "fixed_cost": fc, "wildcard": wild[f]["total"],
                         "wildcard_parts": {"service_income": wild[f]["service_income"],
                                            "interest": wild[f]["interest"],
                                            "one_offs": wild[f]["one_offs"]},
                         "total": tot, "discounted": tot / (1 + disc) ** t}
            self.state["firms"][f]["npv"] += profit[f]["discounted"]
        self.state["last_results"] = {"x": xs, "markets": mk, "profit": profit}
        rec.update(x=xs, markets=mk, profit=profit)

        # 3: stock update
        self._update_stocks(t, mk, profit)
        rec["stocks_after_update"] = {f: copy.deepcopy(self.state["firms"][f]["stocks"]) for f in self.firm_ids}

        # 4: firm LLMs (parallel); moves stay private until next round
        pub = self.public_view(t)
        words = self.cfg["strategy"]["move_max_words"]
        if self.dm_on:
            sys_firm, val_firm, fb_firm = self.gm.firm_system, lambda d: dmmod.validate_firm_dm(d, words), dmmod.FIRM_FALLBACK
        else:
            sys_firm = lambda f: agents.FIRM_SYSTEM.format(firm_id=f, n=len(self.firm_ids),   # noqa: E731
                                                           disc=self.cfg["strategy"]["discount_rate_yr"], words=words)
            val_firm, fb_firm = lambda d: agents.validate_firm(d, words), agents.FIRM_FALLBACK

        human = {}
        if self.ctl:   # control point 2: human moves replace the firm LLM (its call is skipped)
            human = self._ctl_apply(t, self.ctl.point(self, t, "moves"), "moves")
            pub = self.public_view(t)   # a shock here may add a headline

        def ask(f):
            view = {"public": pub, "private": self.private_view(f)}
            system = sys_firm(f)
            persona = self.cfg["strategy"].get("firm_personas", {}).get(f)
            if persona and t >= persona.get("active_from_round", 1):
                view["private"]["persona"] = persona
                suffix = ("\n\nAdopt the persistent persona in your private data when choosing your strategy. "
                          "Its ambitions do not grant extra money or override the market rules.")
                if hasattr(system, "cache_prefix_length"):
                    system = dmmod.SystemPrompt(system[:system.cache_prefix_length],
                                               system[system.cache_prefix_length:] + suffix)
                else:
                    system += suffix
            return self.llm.call_json(f"firm:{f}", system, agents.firm_user(view), val_firm, fb_firm)
        ask_ids = [f for f in self.firm_ids if f not in human]
        res = {}
        if ask_ids:
            with ThreadPoolExecutor(len(ask_ids)) as ex:
                res = dict(zip(ask_ids, ex.map(ask, ask_ids)))
        moves = {f: human[f] if f in human else res[f][0] for f in self.firm_ids}
        self._move_source = {f: "human" if f in human else ("fallback" if res[f][1].get("fallback") else "llm")
                             for f in self.firm_ids}
        if self.ctl:   # control point 3: read the LLM moves, replace any of them
            rev = self._ctl_apply(t, self.ctl.point(self, t, "review", {"llm_moves": moves}), "review")
            for f, mv in rev.items():
                moves[f], self._move_source[f] = mv, "human"
        if self.dm_on:
            return self._step_dm(t, rec, moves, pub)
        rec["moves"] = {f: {**mv, "source": self._move_source[f]} for f, mv in moves.items()}

        # 5: scenarios
        S = self.cfg["strategy"]
        full = self.full_state(t)
        gen, gmeta = self.llm.call_json(
            "generator", agents.gen_system(S["n_scenarios_min"], S["n_scenarios_max"], self.firm_ids),
            agents.gen_user(full, moves),
            lambda d: agents.validate_gen(d, S["n_scenarios_min"], S["n_scenarios_max"], self.firm_ids),
            agents.gen_fallback(S["n_scenarios_min"]))
        scenarios = gen["scenarios"]

        # 6: effects
        rev = self.cfg["base_firm"]["equipment_revenue_per_month"]
        ev, emeta = self.llm.call_json(
            "evaluator", agents.eval_system(self.firm_ids, self.market_ids, rev),
            agents.eval_user(full, moves, scenarios),
            agents.make_eval_validator(scenarios, self.firm_ids, self.market_ids, S["limits"], rev),
            {"scenarios": [{"scenario_id": s["scenario_id"], "effects": []} for s in scenarios]})
        H = S.get("preview_horizon_months", 0)
        baseline_npv = self.project(self.state["firms"], self.state["exogenous"], t, H) if H else None
        for s in scenarios:
            s.update(ev[s["scenario_id"]])
            s["impact_preview"] = self.impact_preview(t, s["effects"], baseline_npv)

        # 7: decision model
        request = {"schema_version": self.cfg["schema_version"], "run_id": self.run_id, "round": t,
                   "state": full, "strategic_moves": moves, "scenarios": scenarios,
                   "apply_mode": S["apply_mode"]}
        try:
            response = self.dm.evaluate(request)
            probs, warn = validate_response(response, request)
        except Exception as e:  # noqa: BLE001 - the decision model must never stop the simulation
            response = self.dm_fallback.evaluate(request)
            probs, _ = validate_response(response, request)
            warn = f"decision model failed ({type(e).__name__}: {str(e)[:200]}); used fallback {self.dm_fallback.model_id}"
            response["fallback_used"] = True

        # firm calls finish in thread order; sort so logs are deterministic (firms in id order, then generator, evaluator)
        order = {f"firm:{f}": i for i, f in enumerate(self.firm_ids)} | {"generator": 1000, "evaluator": 1001}
        round_calls = sorted(self.llm.calls[n_calls0:], key=lambda c: order.get(c["role"], 2000))

        # 8: apply
        effects, chosen = combine(scenarios, probs, S["apply_mode"], self.rng)
        applied = self.apply_effects(t, effects)
        for f in self.firm_ids:
            self.state["firms"][f]["moves"].append({"round": t, **moves[f]})
        if response.get("x_override"):
            applied["x_override"] = self._apply_x_override(response["x_override"])
        self._grow_exogenous()

        rec.update(scenarios=scenarios, decision_request_file=f"decision_round_{t:03d}_request.json",
                   decision_response=response, probabilities=probs, probability_warning=warn,
                   chosen_scenario=chosen, applied=applied,
                   x_next={f: {m: self.compute_x(f, m) for m in self.market_ids} for f in self.firm_ids},
                   exogenous_next=copy.deepcopy(self.state["exogenous"]),
                   llm_calls=[{k: v for k, v in c.items() if k not in ("raw", "system", "user", "parsed")}
                              | {"raw": c.get("raw", "")[:1500]}
                              for c in round_calls],
                   llm_cost_usd_cumulative=self.llm.cost_usd)
        if self.ctl:
            rec["interventions"] = self.ctl.applied_in_round(t)
        self.history.append(rec)
        self._save_round(t, rec, request)
        # full prompts and replies of this round's LLM calls, for auditing and prompt tuning
        with open(os.path.join(self.out_dir, f"llm_calls_round_{t:03d}.json"), "w") as fh:
            json.dump(round_calls, fh, indent=1, default=float)
        self._export("running")
        return rec

    def _step_dm(self, t, rec, moves, pub):
        """Steps 5-8 with the dungeon master (docs/dm-spec.md): narrator, die check, mapper, code odds and
        priced effects, decision model on schema 0.2, then the sampled scenario is applied."""
        S = self.cfg["strategy"]
        full = self.full_state(t)
        ev = self.events.draw(t) if self.events else None
        out = self.gm.run(t, moves, pub, events=ev)
        nm, scenarios, minfo = out["normalised"], out["scenarios"], out["moves"]
        rec["moves"] = {f: {"move": nm[f]["move"], "rationale": nm[f]["rationale"],
                            "budget_eur_m": nm[f]["budget_eur_m"], "budget_requested_eur_m": nm[f]["budget_requested_eur_m"],
                            "budget_source": nm[f]["budget_source"], "cash_capped": nm[f]["cash_capped"],
                            "no_roll": nm[f]["no_roll"], "source": self._move_source[f]} for f in self.firm_ids}
        H = S.get("preview_horizon_months", 0)
        baseline_npv = self.project(self.state["firms"], self.state["exogenous"], t, H) if H else None
        for s in scenarios:
            s["impact_preview"] = self.impact_preview(t, s["effects"], baseline_npv)
        request = {"schema_version": "0.2", "run_id": self.run_id, "round": t, "state": full,
                   "strategic_moves": {f: {"move": m["move"], "rationale": m["rationale"]} for f, m in rec["moves"].items()},
                   "scenarios": [{k: v for k, v in s.items() if k not in self._request_hidden_keys()} for s in scenarios],
                   "apply_mode": S["apply_mode"],
                   "dm": {"moves": {f: _dm_move_view(minfo[f], self._dc_internal()) for f in self.firm_ids},
                          "firms": {f: {"headroom": minfo[f]["headroom"], "debt": 0.0,
                                        "open_projects": self._open_projects(f)} for f in self.firm_ids}}}
        try:
            response = self.dm.evaluate(request)
            probs, warn = validate_response(response, request)
        except Exception as e:  # noqa: BLE001
            response = self.dm_fallback.evaluate(request)
            probs, _ = validate_response(response, request)
            warn = f"decision model failed ({type(e).__name__}: {str(e)[:200]}); used fallback {self.dm_fallback.model_id}"
            response["fallback_used"] = True
        effects, chosen = combine(scenarios, probs, S["apply_mode"], self.rng)
        self.gm.record_outcomes(t, chosen, minfo, scenarios)
        if ev:
            effects = list(effects) + ev["effects"]
        effects, xcap = cap_log_multipliers(effects)
        applied = self.apply_effects(t, effects)
        if response.get("x_override"):   # decided: ignored with the DM on, it would create effects nobody paid for
            warn = ((warn + "; ") if warn else "") + "x_override ignored: the DM conserves money (dm.enabled)"
        for f in self.firm_ids:
            self.state["firms"][f]["moves"].append({"round": t, **rec["moves"][f]})
        self._grow_exogenous()
        n_calls = len(self.llm.calls) - self._n_calls0   # skipped firm calls (human moves) are not counted
        rec.update(scenarios=scenarios, decision_request_file=f"decision_round_{t:03d}_request.json",
                   decision_response=response, probabilities=probs, probability_warning=warn,
                   chosen_scenario=chosen, applied=applied,
                   dm={"moves": minfo, "log": out["log"], "ledger": out["ledger"], "x_cap": xcap},
                   events=ev,
                   x_next={f: {m: self.compute_x(f, m) for m in self.market_ids} for f in self.firm_ids},
                   exogenous_next=copy.deepcopy(self.state["exogenous"]),
                   llm_calls=[{k: v for k, v in c.items() if k not in ("raw", "system", "user", "parsed")}
                              | {"raw": c.get("raw", "")[:1500]} for c in self.llm.calls[self._n_calls0:]],
                   llm_cost_usd_cumulative=self.llm.cost_usd)
        if self.ctl:
            rec["interventions"] = self.ctl.applied_in_round(t)
        self.history.append(rec)
        self._save_round(t, rec, request)
        with open(os.path.join(self.out_dir, f"llm_calls_round_{t:03d}.json"), "w") as fh:
            json.dump(self.llm.calls[self._n_calls0:], fh, indent=1, default=float)
        if self.gm.book or self.events:
            from .params import used
            if self.gm.book:
                with open(os.path.join(self.out_dir, "precedents.json"), "w") as fh:
                    json.dump(self.gm.book.records, fh, indent=1, default=float)
            with open(os.path.join(self.out_dir, "parameters_used.json"), "w") as fh:
                json.dump(used(), fh, indent=1, default=float)
        self._export("running")
        return rec

    def _dc_internal(self):
        return bool(self.gm and self.gm.rater_on)

    def _request_hidden_keys(self):
        return ("lines_llm", "code_prior") if self._dc_internal() else ("lines_llm",)

    # ------------------------------------------------------------ human controls (sim/control.py)
    def _ctl_apply(self, t, recs, at):
        """Apply the records due at a control point. Shocks change state now; moves are returned
        {firm: move dict in the firm LLM's shape} so they go through the same DM pricing."""
        moves = {}
        for r in recs:
            try:
                if r["kind"] == "move":
                    if not self.dm_on:
                        self.ctl.done(r, "rejected", "human moves need dm.enabled = true")
                        continue
                    mv = dmmod.validate_firm_dm({"move": r["move"], "budget_eur_m": r["budget_eur_m"],
                                                 "rationale": r.get("rationale", "")},
                                                self.cfg["strategy"]["move_max_words"])
                    if r["firm_id"] in moves:   # two moves for one firm at one point: the later one wins
                        self.ctl.log[-1 - [x.get("firm_id") for x in reversed(self.ctl.log)].index(r["firm_id"])]["status"] = "superseded"
                    moves[r["firm_id"]] = mv
                    self.ctl.done(r, "applied", result={"move": mv["move"], "budget_raw": mv["budget_raw"]})
                else:
                    before, after = shocks.apply_shock(self, t, at, r)
                    self.ctl.done(r, "applied", before=before, after=after)
            except Exception as e:  # noqa: BLE001 - bad input never stops the run
                self.ctl.done(r, "rejected", f"{type(e).__name__}: {e}")
        return moves

    def control_view(self, t, at, extra=None):
        """What a human needs at a pause: the public view, every firm's private view and, at review, the LLM moves."""
        v = {"round": t, "at": at, "accepts": ctlmod.ACCEPTS[at], "firm_ids": self.firm_ids,
             "market_ids": self.market_ids, "dm_enabled": self.dm_on,
             "exogenous": {m: {k: e[k] for k in shocks.EXO_SHOCK_TARGETS} for m, e in self.state["exogenous"].items()},
             "limits": {"move_max_words": self.cfg["strategy"]["move_max_words"],
                        "wildcard_max_eur_m": self.cfg["strategy"]["limits"]["wildcard_abs_max_months_revenue"]
                        * self.cfg["base_firm"]["equipment_revenue_per_month"]},
             "shock_targets": {"exogenous": shocks.EXO_SHOCK_TARGETS, "firm_inputs": shocks.FIRM_SHOCK_TARGETS},
             "queued": self.ctl.queue if self.ctl else []}
        if self.state["last_results"] is not None:
            v["public"] = self.public_view(t)
            v["firms"] = {}
            for f in self.firm_ids:
                fv = {"private": self.private_view(f), "llm_move": ((extra or {}).get("llm_moves") or {}).get(f)}
                if self.dm_on:
                    fv["headroom_eur_m"] = dmmod.headroom(self, f, self.cfg["dm"])
                    fv["price_list"] = dmmod.price_list_text(self.gm.ys, f)
                    fv["open_projects"] = self._open_projects(f)
                v["firms"][f] = fv
        return v

    def _open_projects(self, f):
        st = self.state["firms"][f]
        return ([{"kind": "capacity", "arrives_round": p["arrives_round"], "units": p["units"]} for p in st["stocks"]["capacity_pipeline"]]
                + [{"kind": "knowledge", "arrives_round": p["arrives_round"], "eur_m": p["amount"]} for p in st["stocks"]["knowledge_pipeline"]]
                + [{"kind": x["kind"], "arrives_round": x["round"], "value": x["value"]} for x in st.get("scheduled", [])])

    def _export(self, status):
        """Refresh the demo output folder (<run>/export/); never stops the simulation."""
        if not self.cfg.get("export", True):
            return
        try:
            from .export import export_run
            export_run(self.out_dir, status=status)
        except Exception as e:  # noqa: BLE001
            print(f"warning: export failed: {type(e).__name__}: {e}")
            return
        if self.cfg.get("report", True):
            try:
                from .report import write_report
                write_report(self.out_dir)
            except Exception as e:  # noqa: BLE001
                print(f"warning: report failed: {type(e).__name__}: {e}")

    def _update_stocks(self, t, mk, profit):
        st, cal = self.cfg["stocks"], self.cal
        dK, dR, dB = (monthly(st[k]) for k in ("capacity_depreciation_yr", "knowledge_depreciation_yr", "customer_churn_yr"))
        for i, f in enumerate(self.firm_ids):
            s = self.state["firms"][f]["stocks"]
            s["cash"] += profit[f]["total"]
            for m in self.market_ids:
                s["customer_base"][m] = (1 - dB) * s["customer_base"][m] + mk[m]["quantities"][i]
                s["capacity"][m] = (1 - dK) * s["capacity"][m] + (dK * cal["K0"] if st["maintenance_investment"] else 0)
            s["knowledge"] = (1 - dR) * s["knowledge"] + (cal["rd_spend0"] if st["maintenance_investment"] else 0)
            # arrivals due next round
            for p in [p for p in s["capacity_pipeline"] if p["arrives_round"] <= t + 1]:
                s["capacity"][p["market"]] += p["units"]
                s["capacity_pipeline"].remove(p)
            for p in [p for p in s["knowledge_pipeline"] if p["arrives_round"] <= t + 1]:
                s["knowledge"] += p["amount"] * p["success"]
                s["knowledge_pipeline"].remove(p)
            F = self.state["firms"][f]
            for x in [x for x in F.get("scheduled", []) if x["round"] <= t + 1]:
                self._apply_scheduled(F, f, x)
                F["scheduled"].remove(x)
            F["pending_wildcard"] = [w for w in F["pending_wildcard"] if w["round"] > t]

    def apply_effects(self, t, effects, dry=False):
        """Apply effects so they take hold in round t+1. With dry=True, work on copies and return them."""
        st = self.cfg["stocks"]
        firms = copy.deepcopy(self.state["firms"]) if dry else self.state["firms"]
        exo = copy.deepcopy(self.state["exogenous"]) if dry else self.state["exogenous"]
        log = []
        for e in effects:
            mkts = self.market_ids if e["market_id"] == "all" else [e["market_id"]]
            t_, op, v, f = e["target"], e["op"], e["value"], e["firm_id"]
            entry = dict(e)
            if t_ in X_TARGETS:
                for m in mkts:
                    mod = firms[f]["modifiers"][m][t_]
                    if op == "mul":
                        mod["mul"] *= v
                        mod["add"] *= v
                    else:
                        mod["add"] += v / (len(mkts) if t_ == "fixed_cost" else 1)
            elif t_ == "wildcard":
                firms[f]["pending_wildcard"].append({"round": t + 1, "amount": v, "label": e.get("note", "")})
            elif t_ == "dm_cash":       # DM: the move's budget (and any overrun), paid next round
                firms[f]["pending_wildcard"].append({"round": t + 1, "amount": v, "label": e.get("note", "")})
            elif t_ == "dm_funded":     # DM: euros of list value, turned into stock or input changes by the engine's laws
                self._book_funded(firms[f], f, e["input"], v, t)
            elif t_ in ("invest_capacity", "invest_knowledge"):
                cash = firms[f]["stocks"]["cash"]
                committed = -sum(w["amount"] for w in firms[f]["pending_wildcard"] if w["round"] == t + 1 and w["amount"] < 0)
                avail = max(cash - committed, 0.0)
                spend = min(v, avail) if st["cash_gate"] == "scale_down" else v
                entry["spend_after_cash_gate"] = spend
                if spend > 0:
                    firms[f]["pending_wildcard"].append({"round": t + 1, "amount": -spend, "label": t_})
                    if t_ == "invest_capacity":
                        for m in mkts:
                            firms[f]["stocks"]["capacity_pipeline"].append(
                                {"market": m, "units": spend / len(mkts) / self.cal["capex_per_unit"],
                                 "arrives_round": t + 1 + st["capacity_build_lag_rounds"]})
                    else:
                        # dry runs (previews) use the expected success of 1.0 and leave the random stream untouched
                        succ = 1.0 if dry else float(np.exp(self.rng.normal(-st["knowledge_noise_sd"] ** 2 / 2,
                                                                           st["knowledge_noise_sd"])))
                        firms[f]["stocks"]["knowledge_pipeline"].append(
                            {"amount": spend, "success": succ, "arrives_round": t + 1 + st["knowledge_lag_rounds"]})
            elif t_ == "customer_base":
                for m in mkts:
                    b = firms[f]["stocks"]["customer_base"]
                    b[m] = b[m] * v if op == "mul" else max(b[m] + v, 0.0)
            elif t_ in EXO_TARGETS:
                for m in mkts:
                    if t_ == "tariff_pct":
                        cur = exo[m]["tariff_pct"][f]
                        exo[m]["tariff_pct"][f] = max(cur * v if op == "mul" else cur + v, 0.0)
                    else:
                        cur = exo[m][t_]
                        exo[m][t_] = cur * v if op == "mul" else cur + v
                    if not dry:
                        self.state["exogenous_log"].append({"round": t, "market": m, "variable": t_,
                                                            "firm_id": f, "op": op, "value": v,
                                                            "note": e.get("note", "")})
            log.append(entry)
        if dry:
            return firms, exo
        return {"effects": log}

    def _book_funded(self, F, f, inp, eur, t):
        """Inverse of the yardstick's list prices: `eur` of list value becomes exactly the priced change."""
        st, dmc = self.cfg["stocks"], self.cfg["dm"]
        lag = int(dmc["lags_rounds"][inp])
        nm = len(self.market_ids)
        if eur <= 0:
            return
        if inp == "capacity":
            for m in self.market_ids:
                F["stocks"]["capacity_pipeline"].append({"market": m, "units": eur / nm / self.cal["capex_per_unit"],
                                                         "arrives_round": t + 1 + st["capacity_build_lag_rounds"]})
        elif inp == "appeal":
            F["stocks"]["knowledge_pipeline"].append({"amount": eur, "success": 1.0,
                                                      "arrives_round": t + 1 + st["knowledge_lag_rounds"]})
        elif inp in ("marginal_cost", "fixed_cost"):
            pct = eur / dmc["list_price"][f"{inp}_eur_m_per_pct"]
            F["scheduled"].append({"round": t + lag, "kind": inp, "market": "all", "value": max(1 - pct / 100, 0.05)})
        elif inp == "customer_base":
            pct = eur / dmc["list_price"]["customer_base_eur_m_per_pct"]
            F["scheduled"].append({"round": t + lag, "kind": "customer_base_pct", "market": "all", "value": pct})
        elif inp == "market_access":
            k = dmc["list_price"]["market_access_k_eur_m"]
            F["scheduled"].append({"round": t + lag, "kind": "market_access_log", "market": "all",
                                   "value": eur / (k * nm)})
        else:
            raise ValueError(inp)

    def _apply_scheduled(self, F, f, x):
        """Delayed DM changes, applied when due (called from the stock update)."""
        kind, v = x["kind"], x["value"]
        for m in self.market_ids:
            mods = F["modifiers"][m]
            if kind in ("marginal_cost", "fixed_cost"):
                mods[kind]["mul"] *= v
                mods[kind]["add"] *= v
            elif kind == "customer_base_pct":
                F["stocks"]["customer_base"][m] *= 1 + v / 100
            elif kind == "market_access_log":
                n0 = self.compute_x(f, m, F["stocks"], mods)["market_access"]
                n1 = 1 - (1 - n0) * math.exp(-v)
                mods["market_access"]["add"] += n1 - n0

    def project(self, firms, exo, t, H):
        """Code-only projection: run months t+1..t+H with no LLM and no new moves, from the given
        firms/exogenous state. Returns each firm's profit discounted to round t. Stocks evolve with their
        lags, decay and churn; pipelines arrive on schedule; exogenous variables keep growing."""
        saved = (self.state["firms"], self.state["exogenous"])
        self.state["firms"], self.state["exogenous"] = copy.deepcopy(firms), copy.deepcopy(exo)
        disc = r_monthly(self.cfg["strategy"]["discount_rate_yr"])
        npv = {f: 0.0 for f in self.firm_ids}
        p_start = {m: self.state_prices(m) for m in self.market_ids}
        try:
            for k in range(1, H + 1):
                tt = t + k
                self._grow_exogenous()
                xs = {f: {m: self.compute_x(f, m) for m in self.market_ids} for f in self.firm_ids}
                wild = {f: self.wildcard_now(f, tt)["total"] for f in self.firm_ids}
                mk = self.solve_all(xs, p_start, tol=self.cfg["solver"].get("projection_tol", 1e-6))
                p_start = {m: mk[m]["prices"] for m in self.market_ids}
                profit = {}
                for i, f in enumerate(self.firm_ids):
                    tot = sum(mk[m]["gross_profit"][i] - xs[f][m]["fixed_cost"] for m in self.market_ids) + wild[f]
                    profit[f] = {"total": tot}
                    npv[f] += tot / (1 + disc) ** k
                self._update_stocks(tt, mk, profit)
        finally:
            self.state["firms"], self.state["exogenous"] = saved
        return npv

    def state_prices(self, m):
        lr = self.state.get("last_results")
        return lr["markets"][m]["prices"] if lr else None

    def impact_preview(self, t, effects, baseline_npv=None):
        """Two previews per firm, both code-only:
        - next month: change in profit from the scenario's x and exogenous effects (prices re-solved) vs. its
          one-off money; wildcard_share = |money| / (|money| + |x part|).
        - long run: change in discounted profit over `preview_horizon_months` vs. a no-scenario baseline,
          so investments show both their cost and their lagged benefit (delta_npv_horizon).
        Scenarios with no effects get exact zeros without solving; repeated effect lists within a round reuse
        the first result (both give the same numbers as a full computation)."""
        H = self.cfg["strategy"].get("preview_horizon_months", 0)
        if not effects:
            lim = self.cfg["strategy"]["limits"]
            zero = {"delta_profit_from_x": 0.0, "one_off_money": 0, "wildcard_share": 0.0,
                    "high_wildcard_share": 0.0 > lim.get("flag_wildcard_share_above", 1.0)}
            if H:
                zero.update(horizon_months=H, delta_npv_horizon=0.0)
            return {f: dict(zero) for f in self.firm_ids}
        key = (t, id(baseline_npv), json.dumps(effects, sort_keys=True, default=str))
        cache = getattr(self, "_preview_cache", None)
        if cache is None or cache.get("_round") != t:
            cache = self._preview_cache = {"_round": t}
        if key in cache:
            return copy.deepcopy(cache[key])
        out = self._impact_preview(t, effects, baseline_npv, H)
        cache[key] = copy.deepcopy(out)
        return out

    def _impact_preview(self, t, effects, baseline_npv, H):
        firms, exo = self.apply_effects(t, effects, dry=True)
        base_x = {f: {m: self.compute_x(f, m) for m in self.market_ids} for f in self.firm_ids}
        new_x = {f: {m: self.compute_x(f, m, firms[f]["stocks"], firms[f]["modifiers"][m]) for m in self.market_ids}
                 for f in self.firm_ids}
        saved = self.state["exogenous"]
        base = self.solve_all(base_x)
        self.state["exogenous"] = exo
        new = self.solve_all(new_x)
        self.state["exogenous"] = saved
        npv_new = self.project(firms, exo, t, H) if H else None
        lim = self.cfg["strategy"]["limits"]
        out = {}
        for i, f in enumerate(self.firm_ids):
            dx = sum(new[m]["gross_profit"][i] - base[m]["gross_profit"][i] for m in self.market_ids) \
                 - sum(new_x[f][m]["fixed_cost"] - base_x[f][m]["fixed_cost"] for m in self.market_ids)
            money = sum(w["amount"] for w in firms[f]["pending_wildcard"] if w["round"] == t + 1) - \
                    sum(w["amount"] for w in self.state["firms"][f]["pending_wildcard"] if w["round"] == t + 1)
            denom = abs(dx) + abs(money)
            share = (abs(money) / denom) if denom > 1e-12 else 0.0
            out[f] = {"delta_profit_from_x": dx, "one_off_money": money, "wildcard_share": share,
                      "high_wildcard_share": share > lim.get("flag_wildcard_share_above", 1.0)}
            if H:
                out[f]["horizon_months"] = H
                out[f]["delta_npv_horizon"] = float(npv_new[f] - baseline_npv[f])
        return out

    def _apply_x_override(self, xo):
        """Optional decision-model output: set x values directly, stored as permanent modifiers."""
        done = []
        for f, per_m in xo.items():
            for m, vals in (per_m or {}).items():
                if f not in self.firm_ids or m not in self.market_ids:
                    continue
                for k, v in vals.items():
                    if k in X_TARGETS and isinstance(v, (int, float)) and math.isfinite(v):
                        cur = self.compute_x(f, m)[k]
                        self.state["firms"][f]["modifiers"][m][k]["add"] += float(v) - cur
                        done.append({"firm_id": f, "market_id": m, "x": k, "value": float(v)})
        return done

    def _grow_exogenous(self):  # noqa: D401
        for e in self.state["exogenous"].values():
            e["expenditure"] *= (1 + e["growth_pct_yr"] / 100) ** (1 / 12)

    # ------------------------------------------------------------ I/O
    def _save_round(self, t, rec, request):
        os.makedirs(self.out_dir, exist_ok=True)
        with open(os.path.join(self.out_dir, f"round_{t:03d}.json"), "w") as fh:
            json.dump(rec, fh, indent=1, default=float)
        with open(os.path.join(self.out_dir, f"decision_round_{t:03d}_request.json"), "w") as fh:
            json.dump(request, fh, indent=1, default=float)

    def summary(self):
        rows = []
        for r in self.history:
            for i, f in enumerate(self.firm_ids):
                rows.append({"round": r["round"], "firm_id": f,
                             **{f"price_{m}": r["markets"][m]["prices"][i] for m in self.market_ids},
                             **{f"share_{m}": r["markets"][m]["shares"][i] for m in self.market_ids},
                             "profit": r["profit"][f]["total"], "wildcard": r["profit"][f]["wildcard"],
                             "cash_after": r["stocks_after_update"][f]["cash"], "move": r["moves"][f]["move"],
                             "chosen_scenario": r["chosen_scenario"]})
        return {"run_id": self.run_id, "calibration": self.cal, "rounds": len(self.history),
                "npv": {f: self.state["firms"][f]["npv"] for f in self.firm_ids},
                "llm_cost_usd": self.llm.cost_usd,
                "llm_calls": len(self.llm.calls),
                "llm_fallbacks": sum(c["fallback"] for c in self.llm.calls),
                "exogenous_log": self.state["exogenous_log"],
                "timeseries": rows}

    def _checkpoint(self):
        """Pickle the whole simulation after each round so `run.py --resume <run_dir>` can continue a killed run."""
        if not self.cfg.get("checkpoint", True):
            return
        import pickle
        mf, self.llm.mock_fn = self.llm.mock_fn, None    # closures do not pickle; restored on resume
        key, k2 = self.llm.cfg.get("api_key"), self.cfg["llm"].get("api_key")   # never write the key to disk
        self.llm.cfg["api_key"] = self.cfg["llm"]["api_key"] = None
        try:
            tmp = os.path.join(self.out_dir, "checkpoint.pkl.tmp")
            with open(tmp, "wb") as fh:
                pickle.dump(self, fh)
            os.replace(tmp, os.path.join(self.out_dir, "checkpoint.pkl"))
        finally:
            self.llm.mock_fn = mf
            self.llm.cfg["api_key"], self.cfg["llm"]["api_key"] = key, k2

    @classmethod
    def resume(cls, run_dir):
        import pickle
        with open(os.path.join(run_dir, "checkpoint.pkl"), "rb") as fh:
            sim = pickle.load(fh)
        if sim.llm.mock:
            if not sim.dm_on:
                raise RuntimeError("resume of a mock run needs dm.enabled (the legacy mock replies are not resumable)")
            seed = sim.cfg["seed"]
            sim.llm.mock_fn = lambda role, user: dmmod.mock_dm(role, user, seed)   # noqa: E731
        else:
            sim.llm.cfg["api_key"] = sim.cfg["llm"]["api_key"] = load_config(None)["llm"]["api_key"]
        if not hasattr(sim, "ctl"):   # checkpoints from before the control protocol
            sim.ctl = None
        if sim.ctl:
            sim.ctl.after_resume(len(sim.history))
        return sim

    def run(self, rounds=None):
        os.makedirs(self.out_dir, exist_ok=True)
        with open(os.path.join(self.out_dir, "config.json"), "w") as fh:
            cfg = copy.deepcopy(self.cfg)
            if cfg.get("llm", {}).get("api_key"):
                cfg["llm"]["api_key"] = "<redacted>"     # never write the key to output files
            json.dump(cfg, fh, indent=1)
        with open(os.path.join(self.out_dir, "calibration.json"), "w") as fh:
            json.dump(self.cal, fh, indent=1, default=float)   # lets the export show calibration while running
        try:
            while len(self.history) < (rounds or self.cfg["rounds"]):
                self.step()
                self._checkpoint()
                if self.ctl:   # control point 4: after the round is saved; shocks here hit next round
                    t = self.state["round"]
                    self._ctl_apply(t, self.ctl.point(self, t, "round_end"), "round_end")
                    if self.ctl.stop_requested():
                        self._stopped_early = True
                        break
        except ctlmod.PauseExit:
            self._export("paused")
            raise
        except BaseException:
            if self.ctl:
                self.ctl.finish("failed")
            # mark the run failed (e.g. LLM budget reached, network down) so a polling demo does not wait forever
            self._export("failed")
            raise
        s = self.summary()
        with open(os.path.join(self.out_dir, "summary.json"), "w") as fh:
            json.dump(s, fh, indent=1, default=float)
        self._export("complete")
        if self.ctl:
            self.ctl.finish("stopped" if getattr(self, "_stopped_early", False) else "complete")
        return s


def cap_log_multipliers(effects):
    """Compose multiplicative input effects per (firm, input) in log space and clip the sum to the registry's
    x_log_cap (research: one cap for all mechanisms; a binding cap flags double counting). Returns (effects, log)."""
    from .params import P
    lo, hi = P("x_log_cap")
    tot = {}
    for e in effects:
        if e["target"] in X_TARGETS and e["op"] == "mul" and e["value"] > 0:
            k = (e["firm_id"], e["target"])
            tot[k] = tot.get(k, 0.0) + math.log(e["value"])
    log, scale = [], {}
    for k, v in tot.items():
        if v < lo or v > hi:
            scale[k] = (hi if v > hi else lo) / v
            log.append({"firm_id": k[0], "input": k[1], "log_sum": v, "capped_to": hi if v > hi else lo})
    if not scale:
        return effects, log
    out = []
    for e in effects:
        k = (e.get("firm_id"), e["target"])
        if k in scale and e["op"] == "mul" and e["value"] > 0:
            e = {**e, "value": math.exp(math.log(e["value"]) * scale[k]), "clipped": True}
        out.append(e)
    return out, log


def _dm_move_view(mi, dc_internal=False):
    """Per-move fields for the decision request (schema 0.2). With the rater on (decided 2026-11-28), the DM's
    difficulty, odds and priors stay internal: the decision model sees the move, its aim and its stakes only."""
    if dc_internal:
        keep = ("paraphrase", "aim", "aim_source", "aim_list_value", "allotment", "budget_eur_m", "headroom")
        return {k: mi.get(k) for k in keep}
    keep = ("paraphrase", "level", "m", "coverage", "aim", "aim_source", "aim_list_value", "list_budget", "u",
            "allotment", "odds", "budget_eur_m", "headroom", "price_multiplier")
    out = {k: mi.get(k) for k in keep}
    out["modifiers"] = {k: v for k, v in mi["modifiers"].items() if k not in ("headroom",)}
    return out
