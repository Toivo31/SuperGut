"""Setup page, readable effects and firm-state views for the demo UI (market_server.py).

Kept apart from the server so the HTTP handler stays small. Nothing here changes the engine: the setup
is applied to a new run's config, DM parameters are swapped in only while that run steps, and effect rows
are computed from the round record with the engine's own laws.
"""
import contextlib
import copy
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "sim-backend"
CALIBRATION_CACHE = BACKEND / "sim" / "data" / "vireon_calibration.json"

from sim import params as dm_params            # noqa: E402  (sys.path set by market_server)
from sim.config import DEFAULT_CONFIG          # noqa: E402
from sim.events import POOL                    # noqa: E402

# Editable run parameters: (path in the config, label, kind, min, max, help)
RUN_PARAMS = [
    ("seed", "Random seed", "int", 0, 10**9, "Same seed and same moves give the same run."),
    ("demand.sigma", "Price elasticity σ (blank = calibrate to the 31.6% margin)", "float_or_null", 1.2, 12,
     "Higher σ means buyers switch more on price."),
    ("base_firm.target_utilisation", "Starting plant utilisation", "float", 0.3, 0.95,
     "Sets the capacity curve; 0.60 gives ~0.9 tariff pass-through."),
    ("base_firm.cash_months_of_revenue", "Starting cash (months of revenue)", "float", 0, 24, ""),
    ("markets.0.growth_pct_yr", "Market growth, %/yr", "float", -50, 50, "Data: 2.8-3.1%/yr."),
    ("markets.0.interest_rate_pct_yr", "Interest on cash, %/yr", "float", -5, 50, ""),
    ("markets.0.tariff_pct", "Starting tariff on every firm, %", "float", 0, 200, "Default 0: no built-in tariff."),
    ("stocks.customer_churn_yr", "Customer churn, share per year", "float", 0, 1, "Lit + data: 15-19%/yr."),
    ("stocks.capacity_depreciation_yr", "Capacity depreciation, share per year", "float", 0, 1, ""),
    ("stocks.knowledge_depreciation_yr", "Knowledge depreciation, share per year", "float", 0, 1, ""),
    ("stocks.knowledge_lag_rounds", "R&D lag, months", "int", 0, 36, "Months before R&D spend raises appeal."),
    ("strategy.discount_rate_yr", "Discount rate, per year", "float", 0, 1, "Firms maximise discounted profit."),
    ("dm.enabled", "Dungeon master on (prices moves, d20 check)", "bool", None, None, "Off = legacy evaluator flow."),
    ("dm.dynamics.rater", "DM rater and precedent book", "bool", None, None, ""),
    ("dm.dynamics.events", "Outside-event pool on", "bool", None, None, "Off = no tariff, petition or disruption draws."),
    ("dm.external_max_pct", "Largest outside (unfunded) change, %", "float", 0, 100, ""),
    ("llm.budget_usd_per_run", "LLM spend cap per run, USD", "float", 0, 5, "Hard stop for live runs."),
]
RUN_PARAM_PATHS = {p[0]: p for p in RUN_PARAMS}

EVENT_PARAMS = {e["event_id"]: e["params"] for e in POOL}
EVENT_PARAM_NAMES = {n for names in EVENT_PARAMS.values() for n in names}
# Disabling an event sets its trigger odds to zero (or ~0 where the code takes a logit). Draw counts are unchanged,
# so the other events keep the same random numbers.
EVENT_OFF = {
    "tariff_regime": lambda: {"tariff_regime_monthly_transitions":
                              [[1.0 if i == j else 0.0 for j in range(len(dm_params.P("tariff_regime_levels_pp")))]
                               for i in range(len(dm_params.P("tariff_regime_levels_pp")))]},
    "uncertainty": lambda: {"uncertainty_on_monthly": 0.0, "uncertainty_persistence_monthly": 0.0},
    "ad_petition": lambda: {"ad_petition_p0_monthly": 1e-12},
    "supply_disruption": lambda: {"disruption_p0_monthly": 1e-12, "disruption_high_util_odds": 1.0},
    "retaliation": lambda: {"retaliation_probability": 0.0},
}
TIERS = ("success_with_cost", "success", "partial", "failure")
TIER_PAYOUT = {"success": "worked: the full planned change is delivered",
               "success_with_cost": "worked, but with an overrun or side cost",
               "partial": "partly worked: about half the planned change is delivered",
               "failure": "fell short: only about 10% of the budget's value is delivered"}
PLAIN = {"capacity": "Plant capacity", "appeal": "Product appeal", "marginal_cost": "Unit cost",
         "market_access": "Market access", "fixed_cost": "Fixed cost", "customer_base": "Customer base",
         "wildcard": "One-off money", "tariff_pct": "Tariff", "knowledge": "Knowledge (R&D stock)",
         "input_cost_index": "Input-cost index", "fx_usd_per_eur": "USD per EUR", "expenditure": "Market size",
         "growth_pct_yr": "Market growth", "interest_rate_pct_yr": "Interest rate", "cash": "Cash"}


# ------------------------------------------------------------------ setup page
def _arrivals(F):
    """Earliest month a queued change reaches each stock or input, keyed like the UI's cards."""
    due = {}
    def put(keys, rnd):
        for k in keys:
            due[k] = min(due.get(k, rnd), rnd)
    for p in F["stocks"].get("knowledge_pipeline", []):
        put(("knowledge", "appeal", "marginal_cost"), int(p["arrives_round"]))
    for p in F["stocks"].get("capacity_pipeline", []):
        put(("capacity_stock", "capacity"), int(p["arrives_round"]))
    kinds = {"marginal_cost": ("marginal_cost",), "fixed_cost": ("fixed_cost",), "appeal": ("appeal",),
             "customer_base_pct": ("customer_base",), "market_access_log": ("market_access",)}
    for x in F.get("scheduled", []):
        put(kinds.get(x["kind"], ()), int(x["round"]))
    return due


def _get(cfg, path):
    cur = cfg
    for part in path.split("."):
        cur = cur[int(part)] if isinstance(cur, list) else cur[part]
    return cur


def _set(cfg, path, value):
    parts = path.split(".")
    cur = cfg
    for part in parts[:-1]:
        cur = cur[int(part)] if isinstance(cur, list) else cur[part]
    last = parts[-1]
    if isinstance(cur, list):
        cur[int(last)] = value
    else:
        cur[last] = value


def calibration_info():
    cached = json.loads(CALIBRATION_CACHE.read_text())
    from sim.calibration.data import find_data_dir
    cached["data_available"] = bool(find_data_dir())
    return cached


def rerun_calibration():
    """Strategy-off fit to the hardcoded Vireon dataset (~20 s). Updates the cache the toggle uses."""
    from sim.calibration.data import find_data_dir
    from sim.calibration.fit import run_calibration
    if not find_data_dir():
        raise ValueError("The Vireon CSVs were not found (set VIREON_DATA_DIR). The cached calibration still works.")
    rep = run_calibration(None, None, sensitivity=False)
    cached = json.loads(CALIBRATION_CACHE.read_text())
    cached.update(fit_window=rep["fit_window"], test_window=rep["test_window"],
                  theta={k: round(v, 4) for k, v in rep["theta"].items()},
                  overlay={k: v for k, v in rep["overlay_config"].items() if not k.startswith("_")})
    CALIBRATION_CACHE.write_text(json.dumps(cached, indent=1, default=float))
    return calibration_info()


def setup_defaults(base_overrides):
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    from sim.config import deep_update
    deep_update(cfg, copy.deepcopy(base_overrides))
    run = []
    for path, label, kind, lo, hi, help_ in RUN_PARAMS:
        value = _get(cfg, path)
        if path == "markets.0.tariff_pct":
            value = 0.0
        run.append({"path": path, "label": label, "kind": kind, "min": lo, "max": hi, "help": help_, "value": value})
    reg = dm_params.registry()
    entry = lambda n: {"name": n, "value": reg[n]["value"], "label": reg[n].get("label"),   # noqa: E731
                       "source": reg[n].get("source") or reg[n].get("note") or ""}
    events = [{"event_id": e["event_id"], "cause": e["cause"], "affects": e["affects"],
               "params": [entry(n) for n in e["params"]]} for e in POOL]
    rulebook = [entry(n) for n in reg if n not in EVENT_PARAM_NAMES]
    safe = copy.deepcopy(cfg)
    safe["llm"]["api_key"] = None
    return {"run": run, "events": events, "rulebook": rulebook, "calibration": calibration_info(),
            "labels": dm_params.LABELS, "config": safe}


def _same_shape(orig, new, name):
    if isinstance(orig, bool) or isinstance(new, bool):
        raise ValueError(f"{name}: expected a number")
    if isinstance(orig, (int, float)):
        if not isinstance(new, (int, float)) or not math.isfinite(new) or new < 0:
            raise ValueError(f"{name}: expected a finite number of 0 or more")
        if any(w in name for w in ("probability", "monthly", "persistence", "share")) and new > 1 and orig <= 1:
            raise ValueError(f"{name}: a probability or share must be between 0 and 1")
        return float(new) if isinstance(orig, float) else new
    if isinstance(orig, list):
        if not isinstance(new, list) or len(new) != len(orig):
            raise ValueError(f"{name}: expected a list of {len(orig)} items")
        return [_same_shape(o, n, name) for o, n in zip(orig, new)]
    if isinstance(orig, dict):
        if not isinstance(new, dict) or set(new) != set(orig):
            raise ValueError(f"{name}: expected keys {sorted(orig)}")
        return {k: _same_shape(orig[k], new[k], name) for k in orig}
    raise ValueError(f"{name}: cannot be edited")


def clean_setup(setup):
    """Validate the setup sent by the UI. Returns {"run": {path: value}, "params": {...}, "events_off": [...],
    "calibrate": bool}. Unknown keys are rejected so a typo never silently does nothing."""
    setup = setup or {}
    if not isinstance(setup, dict):
        raise ValueError("Setup must be an object.")
    out = {"run": {}, "params": {}, "events_off": [], "calibrate": bool(setup.get("calibrate"))}
    for path, value in (setup.get("run") or {}).items():
        if path not in RUN_PARAM_PATHS:
            raise ValueError(f"Unknown parameter {path}.")
        _, label, kind, lo, hi, _ = RUN_PARAM_PATHS[path]
        if kind == "bool":
            if not isinstance(value, bool):
                raise ValueError(f"{label}: expected on or off.")
        elif kind == "float_or_null" and value is None:
            pass
        else:
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError(f"{label}: expected a number.")
            if not lo <= value <= hi:
                raise ValueError(f"{label}: must be between {lo} and {hi}.")
            value = int(value) if kind == "int" else float(value)
        out["run"][path] = value
    reg = dm_params.registry()
    for name, value in (setup.get("params") or {}).items():
        if name not in reg:
            raise ValueError(f"Unknown DM parameter {name}.")
        out["params"][name] = _same_shape(reg[name]["value"], value, name)
    for event_id in setup.get("events_off") or []:
        if event_id not in EVENT_OFF:
            raise ValueError(f"Unknown event {event_id}.")
        out["events_off"].append(event_id)
    return out


def apply_setup_to_config(cfg, setup):
    """Config side of the setup: calibration overlay first, then the edited run parameters on top."""
    from sim.config import deep_update
    if setup["calibrate"]:
        deep_update(cfg, copy.deepcopy(calibration_info()["overlay"]))
    for path, value in setup["run"].items():
        if path == "markets.0.tariff_pct":
            cfg["markets"][0]["tariff_pct"] = {f"F{i + 1}": value for i in range(cfg["n_firms"])} if value else {}
        else:
            _set(cfg, path, value)
    return cfg


def param_overrides(setup):
    out = dict(setup.get("params") or {})
    with patched_params(out):   # an off switch builds on the edited levels
        for event_id in setup.get("events_off") or []:
            out.update(EVENT_OFF[event_id]())
    return out


@contextlib.contextmanager
def patched_params(overrides):
    """Swap DM parameters in for one run's step. P() reads a module registry, so restore it afterwards."""
    reg = dm_params.registry()
    saved = {n: reg[n] for n in overrides}
    try:
        for n, v in overrides.items():
            reg[n] = {**reg[n], "value": v}
        yield
    finally:
        reg.update(saved)


# ------------------------------------------------------------------ firm state per round
def firm_state(sim, rec):
    m = sim.market_ids[0]
    out = {}
    for i, f in enumerate(sim.firm_ids):
        F = sim.state["firms"][f]
        s = rec["stocks_after_update"][f]
        out[f] = {
            "x": {k: rec["x"][f][m][k] for k in ("marginal_cost", "appeal", "capacity", "market_access", "fixed_cost", "wildcard")},
            "xNext": {k: v for k, v in rec["x_next"][f][m].items()},
            "stocks": {"capacity": s["capacity"][m], "knowledge": s["knowledge"],
                       "customer_base": s["customer_base"][m], "cash": float(F["stocks"]["cash"])},
            "pipeline": {"capacity_units": sum(p["units"] for p in F["stocks"]["capacity_pipeline"]),
                         "knowledge_eur_m": sum(p["amount"] * p.get("success", 1) for p in F["stocks"]["knowledge_pipeline"]),
                         "scheduled": len(F.get("scheduled", []))},
            # month each pending change lands, per sidebar card (funded R&D and cost cuts take 12 months)
            "arrivals": _arrivals(F),
            "tariff": rec["exogenous"][m]["tariff_pct"][f],
            "tariffNext": rec["exogenous_next"][m]["tariff_pct"][f] if rec.get("exogenous_next") else None,
            "profit": {k: rec["profit"][f].get(k, 0.0) for k in ("gross_profit", "fixed_cost", "wildcard", "other_income", "total")},
            "price": rec["markets"][m]["prices"][i], "quantity": rec["markets"][m]["quantities"][i],
            "share": rec["markets"][m]["shares"][i], "utilisation": rec["markets"][m]["utilisation"][i],
            "moveSource": (rec.get("moves", {}).get(f) or {}).get("source"),
            "move": (rec.get("moves", {}).get(f) or {}).get("move"),
        }
    e, en = rec["exogenous"][m], (rec.get("exogenous_next") or {}).get(m) or {}
    keys = ("expenditure", "growth_pct_yr", "input_cost_index", "fx_usd_per_eur", "interest_rate_pct_yr")
    market = {k: {"now": e.get(k), "next": en.get(k, e.get(k))} for k in keys}
    return out, market


# ------------------------------------------------------------------ readable effects
def _split_note(note):
    note = note or ""
    head, sep, rest = note.partition(":")
    if sep and head.strip() in TIERS + ("external",):
        return head.strip(), rest.strip()
    return None, note.strip()


def note_reason(note, prefix):
    note = note or ""
    return note[len(prefix) + 1:].strip() if note.startswith(prefix + ":") else note.strip()


def _when(sim, t, effective_round):
    months = effective_round - t
    return "next month" if months <= 1 else f"from round {effective_round} (in {months} months)"


def effect_rows(sim, rec, effects):
    """Turn a scenario's effect lines into rows a person can read: what changes, now -> after, when, why."""
    m = sim.market_ids[0]
    t = rec["round"]
    st, dmc, cal = sim.cfg["stocks"], sim.cfg["dm"], sim.cal
    nm = len(sim.market_ids)
    budgets = {f: (info or {}).get("budget_eur_m") for f, info in ((rec.get("dm") or {}).get("moves") or {}).items()}
    rows = []
    for e in effects:
        f = e.get("firm_id") or "all"
        tier, reason = _split_note(e.get("note"))
        x = rec["x"].get(f, {}).get(m) if f in rec["x"] else None
        s = rec["stocks_after_update"].get(f) if f in rec["stocks_after_update"] else None
        target, op, v = e.get("target"), e.get("op"), float(e.get("value") or 0)
        row = {"firm": f, "tier": tier, "reason": reason, "kind": "outside", "what": PLAIN.get(target, target),
               "now": None, "after": None, "unit": "", "change": "", "when": "next month", "aim": "", "causedBy": "",
               "clipped": bool(e.get("clipped"))}
        if target == "dm_cash":
            row.update(kind="cost", what="Cash: move cost" + (" + overrun" if "overrun" in reason else ""),
                       now=s["cash"] if s else None, unit="€M", change=f"{v:+.2f} €M", when="paid next month")
            row["after"] = row["now"] + v if row["now"] is not None else None
        elif target == "dm_funded":
            inp = e.get("input")
            row.update(kind="funded", what=PLAIN.get(inp, inp))
            if e.get("pct_equiv") is not None:   # the DM's own reading of the allotment (yardstick inverse)
                unit = "pts" if inp == "market_access" else "%"
                row["dmSize"] = f"{e['pct_equiv']:+.2f} {unit}" + (f" in {e['lag_months']} months" if e.get("lag_months") else "")
            budget = budgets.get(f)
            row["funding"] = f"€{v:.2f}M of list value" + (f" from a €{budget:.1f}M budget" if budget else "")
            if inp == "capacity":
                units = v / nm / cal["capex_per_unit"]
                now = s["capacity"][m]
                row.update(now=now, after=now + units, unit="units/month", change=f"{100 * units / now:+.1f}%",
                           when=_when(sim, t, t + 2 + st["capacity_build_lag_rounds"] - 1))
            elif inp == "appeal":
                R = s["knowledge"]
                ratio = (R + v) / R
                now = x["appeal"]
                row.update(now=now, after=now * ratio ** st["knowledge_elasticity_appeal"], unit="index",
                           change=f"{100 * (ratio ** st['knowledge_elasticity_appeal'] - 1):+.2f}% "
                                  f"(unit cost {100 * (ratio ** -st['knowledge_elasticity_mc'] - 1):+.2f}%)",
                           when=_when(sim, t, t + 1 + st["knowledge_lag_rounds"]))
            elif inp in ("marginal_cost", "fixed_cost"):
                pct = v / dmc["list_price"][f"{inp}_eur_m_per_pct"]
                now = x[inp]
                row.update(now=now, after=now * max(1 - pct / 100, 0.05), unit="index" if inp == "marginal_cost" else "€M/month",
                           change=f"{-pct:+.2f}%", when=_when(sim, t, t + int(dmc["lags_rounds"][inp])))
            elif inp == "customer_base":
                pct = v / dmc["list_price"]["customer_base_eur_m_per_pct"]
                now = s["customer_base"][m]
                row.update(now=now, after=now * (1 + pct / 100), unit="customers", change=f"{pct:+.2f}%",
                           when=_when(sim, t, t + int(dmc["lags_rounds"][inp])))
            elif inp == "market_access":
                n0 = x["market_access"]
                n1 = 1 - (1 - n0) * math.exp(-v / (dmc["list_price"]["market_access_k_eur_m"] * nm))
                row.update(now=n0, after=n1, unit="share of buyers", change=f"{100 * (n1 - n0):+.2f} pp",
                           when=_when(sim, t, t + int(dmc["lags_rounds"][inp])))
        elif target in ("marginal_cost", "appeal", "capacity", "market_access", "fixed_cost") and x:
            now = x[target]
            after = now * v if op == "mul" else now + v
            row.update(now=now, after=after, change=f"{100 * (after / now - 1):+.1f}%" if now else f"{v:+.3f}")
        elif target == "wildcard":
            row.update(unit="€M", change=f"{v:+.2f} €M one-off")
        elif target == "customer_base" and s:
            now = s["customer_base"][m]
            after = now * v if op == "mul" else now + v
            row.update(now=now, after=after, unit="customers", change=f"{100 * (after / now - 1):+.1f}%")
        elif target == "tariff_pct":
            now = rec["exogenous"][m]["tariff_pct"].get(f, 0.0) if f != "all" else None
            row.update(now=now, after=(now * v if op == "mul" else now + v) if now is not None else None, unit="%",
                       change=(f"×{v:.3f}" if op == "mul" else f"{v:+.1f} pp"))
        else:
            row["change"] = f"×{v:.3f}" if op == "mul" else f"{v:+.3f}"
        if row["kind"] == "funded" and tier in TIER_PAYOUT:
            # the funded line's note repeats the move's aim whatever the roll; say what the roll delivered instead
            row["aim"], row["reason"] = reason, TIER_PAYOUT[tier][0].upper() + TIER_PAYOUT[tier][1:] + "."
        if e.get("effect_class") in ("serendipity", "side_cost"):   # a side effect of the firm's own move
            row["reason"] = note_reason(e.get("note"), e.get("effect_class"))
            row.update(kind="side", causedBy="its own move (" + ("lucky side effect" if e["effect_class"] == "serendipity"
                                                                 else "bad side effect") + ")")
        elif tier == "external" or e.get("source") == "event_pool" or (row["kind"] == "outside" and tier is None):
            row["kind"] = "outside"
            others = [g for g in sim.firm_ids if g != f and g in reason]
            row["causedBy"] = ("event" if e.get("source") == "event_pool" else
                               ("rival " + ", ".join(others)) if others else "outside event")
            row["tier"] = None
        rows.append(row)
    return rows


def preview_rows(scenario):
    pv = scenario.get("impact_preview") or {}
    return {f: {"next_month_profit": p.get("delta_profit_from_x", 0) + p.get("one_off_money", 0),
                "npv": p.get("delta_npv_horizon")} for f, p in pv.items()}
