"""Serve MarketSimulation.html and advance SuperGut rounds on loopback."""
import argparse
import copy
import json
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "sim-backend"
sys.path.insert(0, str(BACKEND))

from sim import Simulation, load_config
from sim.config import apply_model_choice, deep_update
import market_setup as ms

CALM = "python:examples.decision_model.project_calm:ProjectCALM"
HOST, PORT = "127.0.0.1", 8766
RUNS = BACKEND / "runs"
UI = ROOT / "ui"   # the live sim UI at /sim; the demo page (MarketSimulation.html) is at / and embeds it
DM_CONFIG = BACKEND / "configs" / "dm_dynamics.json"   # the main DM: rulebook DC, pricing, payoff cap, event pool
JUDGE_ROLES = ("generator", "evaluator", "dm_", "company_briefing")
MODELS = [   # OpenRouter ids; cost per round is measured on this sim (~10k tokens in, ~3k out per round)
    {"id": "anthropic/claude-haiku-5.5", "label": "Claude Haiku 5.5 (fast, default)", "usd_per_round": 0.003},
    {"id": "google/gemini-2.5-flash-lite", "label": "Gemini 2.5 Flash Lite (fastest)", "usd_per_round": 0.002},
    {"id": "openai/gpt-4o-mini", "label": "GPT-4o mini", "usd_per_round": 0.003},
    {"id": "openai/gpt-4.1-nano", "label": "GPT-4.1 nano", "usd_per_round": 0.002},
    {"id": "mistralai/mistral-nemo", "label": "Mistral Nemo (cheapest, slow)", "usd_per_round": 0.0004},
]
MODEL_IDS = {m["id"] for m in MODELS}
sessions = {}
lock = threading.Lock()
progress_by_session = {}
progress_lock = threading.Lock()
progress_samples = {key: [] for key in (
    "firm_agents", "scenario_generation", "effect_evaluation", "decision_model", "market_update")}
PROGRESS_STAGES = tuple(progress_samples)


def set_progress(session, stage_key, stage, detail, *, complete=False, failed=False, fallbacks=0):
    if not session:
        return
    now = time.monotonic()
    with progress_lock:
        previous = progress_by_session.get(session)
        if previous and previous.get("complete"):
            previous = None
        if previous and previous.get("active_stage") != stage_key:
            old = previous.get("active_stage")
            if old in progress_samples and not previous.get("failed") and not (complete and failed):
                progress_samples[old].append(now - previous["stage_started_at"])
                del progress_samples[old][:-5]
        same_stage = previous and previous.get("active_stage") == stage_key
        started = previous["stage_started_at"] if same_stage else now
        round_started = previous["round_started_at"] if previous else now
        completed = list(previous.get("completed_stages", [])) if previous else []
        if previous and not same_stage and previous.get("active_stage") in PROGRESS_STAGES:
            completed.append(previous["active_stage"])
        averages = {key: sum(values) / len(values) for key, values in progress_samples.items() if values}
        elapsed = now - started
        ready = all(key in averages for key in PROGRESS_STAGES)
        percent = eta = None
        stage_eta = max(1.0, averages[stage_key] - elapsed) if stage_key in averages else None
        if ready:
            total = sum(averages.values())
            done = sum(averages[key] for key in set(completed)) + min(elapsed, averages.get(stage_key, 0))
            percent = min(98, round(100 * done / total)) if total else None
            eta = max(1.0, total - (now - round_started))
        if complete and not failed:
            if stage_key in progress_samples:
                progress_samples[stage_key].append(elapsed)
                del progress_samples[stage_key][:-5]
            percent, eta, stage_eta = 100, 0.0, 0.0
        elif complete:
            percent, eta, stage_eta = None, None, None
        progress_by_session[session] = {
            "percent": percent, "eta_seconds": eta, "stage_eta_seconds": stage_eta,
            "stage": stage, "detail": detail, "complete": complete, "failed": failed,
            "fallbacks": fallbacks, "active_stage": stage_key,
            "stage_started_at": started, "round_started_at": round_started,
            "completed_stages": completed,
            "events": list(previous.get("events", [])) if previous else [],
        }


def add_event(session, event):
    """Live feed for the loading screen: each firm move, rating, roll, scenario set and pick as it finishes."""
    if not session:
        return
    with progress_lock:
        cur = progress_by_session.get(session)
        if cur is not None and not cur.get("complete"):
            cur.setdefault("events", []).append({**event, "t": round(time.monotonic() - cur["round_started_at"], 1)})


def progress_snapshot(current):
    snapshot = dict(current)
    if snapshot.get("complete") or "stage_started_at" not in snapshot:
        return snapshot
    averages = {key: sum(values) / len(values) for key, values in progress_samples.items() if values}
    if not all(key in averages for key in PROGRESS_STAGES):
        snapshot.update(percent=None, eta_seconds=None, stage_eta_seconds=None)
        return snapshot
    now = time.monotonic()
    active = snapshot["active_stage"]
    elapsed = max(0, now - snapshot["stage_started_at"])
    total = sum(averages.values())
    done = sum(averages[key] for key in set(snapshot["completed_stages"])) + min(elapsed, averages.get(active, 0))
    snapshot.update(percent=min(98, round(100 * done / total)) if total else None,
                    eta_seconds=max(1.0, total - (now - snapshot["round_started_at"])),
                    stage_eta_seconds=max(1.0, averages[active] - elapsed) if active in averages else None)
    return snapshot


class AgentFailure(Exception):
    pass


class PlayerSimulation(Simulation):
    def step_with_move(self, move, mode, budget=None, overrides=None):
        """One round. move=None is an auto round: the F1 agent decides, like the other firms.
        overrides = {firm_id: {"move", "budget"}}: game-master moves that replace those firms' agents this round
        (priced by the DM like any move, as human moves in the control protocol)."""
        overrides = overrides or {}
        original = self.llm.call_json
        original_decision = self.dm.evaluate
        prior = copy.deepcopy(self.state), copy.deepcopy(self.rng.bit_generator.state)
        self.cfg["strategy"]["apply_mode"] = mode
        session = getattr(self, "ui_session", None)
        firm_total = len([f for f in self.firm_ids if f not in overrides and not (f == "F1" and move is not None)])
        firm_done = fallbacks = 0
        counter_lock = threading.Lock()
        set_progress(session, "firm_agents", "Firm agents", f"Waiting for {firm_total} firm decisions…")
        for f, o in overrides.items():
            add_event(session, {"k": "move", "firm": f, "text": o.get("move", ""), "budget": o.get("budget"), "src": "game_master"})
        if move is not None:
            add_event(session, {"k": "move", "firm": "F1", "text": move, "budget": budget, "src": "human"})
        gm = getattr(self, "gm", None)
        original_rate = getattr(gm, "rate", None)
        original_roll = getattr(gm, "roll_outcomes", None)

        def track_rate(t, nm, aims):
            if gm.cfg.get("rater_source") == "decision_model":
                set_progress(session, "scenario_generation", "Scenario generation",
                             "The decision model is rating how hard each move is…", fallbacks=fallbacks)
            out = original_rate(t, nm, aims)
            try:
                add_event(session, {"k": "rate", "ratings": {f: {"level": o.get("level"), "m": o.get("m_final")} for f, o in out.items()}})
            except Exception:  # noqa: BLE001 - the feed must never stop a round
                pass
            return out

        def track_roll(t, nm, roll, mix, src):
            out = original_roll(t, nm, roll, mix, src)
            try:
                add_event(session, {"k": "roll", "rolls": {f: {key: r.get(key) for key in ("d20", "modifier", "total", "dc", "outcome", "level")} for f, r in out.items()}})
            except Exception:  # noqa: BLE001
                pass
            return out

        def with_player(role, system, user, validator, fallback):
            nonlocal firm_done, fallbacks
            firm = role[5:] if role.startswith("firm:") else None
            if firm in overrides:
                o = overrides[firm]
                return validator({"move": o["move"], "rationale": "Game master decision",
                                  "budget_eur_m": o["budget"] if o.get("budget") is not None else ""}), {}
            if role == "firm:F1" and move is not None:
                # With the DM on, the player's move is priced like any firm's: budget from the field, else from the text
                return validator({"move": move, "rationale": "Player decision",
                                  "budget_eur_m": budget if budget is not None else ""}), {}
            stage_for_role = {
                "generator": ("scenario_generation", "Scenario generation", "The scenario model is drafting outcomes…"),
                "dm_rater": ("scenario_generation", "Scenario generation", "The language-model rater is rating the moves (the decision model was unavailable)…"),
                "dm_narrator": ("scenario_generation", "Scenario generation", "The dungeon master is building possible outcomes…"),
                "evaluator": ("effect_evaluation", "Effect evaluation", "The evaluator is checking scenario effects…"),
                "dm_mapper": ("effect_evaluation", "Effect evaluation", "Mapping moves to model effects…"),
            }
            if role.startswith("firm:"):
                set_progress(session, "firm_agents", "Firm agents", f"Firm decisions: {firm_done} of {firm_total} complete", fallbacks=fallbacks)
            elif role in stage_for_role:
                set_progress(session, *stage_for_role[role], fallbacks=fallbacks)
            result, meta = original(role, system, user, validator, fallback)
            try:
                if role.startswith("firm:"):
                    add_event(session, {"k": "move", "firm": firm, "text": (result or {}).get("move", ""), "budget": (result or {}).get("budget_eur_m"), "src": "llm", "fallback": bool(meta.get("fallback"))})
                elif role == "dm_narrator":
                    add_event(session, {"k": "scenarios", "titles": [sc.get("title") or sc.get("scenario_id", "") for sc in (result or {}).get("scenarios", [])]})
                elif role == "dm_mapper":
                    n = sum(len(v.get("lines", [])) for v in (result or {}).values() if isinstance(v, dict))
                    add_event(session, {"k": "mapped", "lines": n})
            except Exception:  # noqa: BLE001 - the feed must never stop a round
                pass
            if role.startswith("firm:"):
                with counter_lock:
                    firm_done += 1
                    fallbacks += int(bool(meta.get("fallback")))
                    done, fallback_count = firm_done, fallbacks
                set_progress(session, "firm_agents", "Firm agents", f"Firm decisions: {done} of {firm_total} complete", fallbacks=fallback_count)
            elif meta.get("fallback"):
                with counter_lock:
                    fallbacks += 1
            if role in ("generator", "evaluator", "dm_narrator", "dm_mapper") and meta.get("fallback"):
                error = meta.get("error") or ""
                if error.startswith(("ProxyError", "ConnectionError", "ConnectTimeout")):
                    raise AgentFailure("OpenRouter is unreachable. Start the dashboard server from your Mac Terminal and retry.")
                raise AgentFailure(f"The OpenRouter {role} did not return a valid result. Retry this round.")
            return result, meta

        def track_decision(request):
            set_progress(session, "decision_model", "Decision model · CALM", "CALM is scoring the candidate outcomes…", fallbacks=fallbacks)
            response = original_decision(request)
            try:
                probs = response.get("probabilities", {}) or {}
                titles = {sc.get("scenario_id"): sc.get("title", "") for sc in request.get("scenarios", [])}
                add_event(session, {"k": "jev", "model": response.get("model_id", ""), "fallback": bool(response.get("fallback_used")),
                                    "probs": [{"title": titles.get(i, i), "p": float(p)} for i, p in sorted(probs.items(), key=lambda kv: -kv[1])]})
            except Exception:  # noqa: BLE001
                pass
            set_progress(session, "market_update", "Market update", "Applying the selected effects to the market…", fallbacks=fallbacks)
            return response

        self.llm.call_json = with_player
        self.dm.evaluate = track_decision
        if original_rate:
            gm.rate = track_rate
        if original_roll:
            gm.roll_outcomes = track_roll
        count = len(self.history)
        try:
            with ms.patched_params(getattr(self, "ui_params", {})):
                rec = self.step()
            for f, mv in rec.get("moves", {}).items():   # say who wrote each move: the player, the game master or the firm AI
                if f in overrides:
                    mv["source"] = "game_master"
                elif f == "F1" and move is not None:
                    mv["source"] = "human"
            decision = rec.get("decision_response", {})
            set_progress(session, "market_update", "Round complete", "Market state updated; results are ready.",
                         complete=True, fallbacks=sum(bool(call.get("fallback")) for call in rec.get("llm_calls", [])) + int(bool(decision.get("fallback_used"))))
            return rec
        except Exception:
            self.state, self.rng.bit_generator.state = prior
            del self.history[count:]
            set_progress(session, "failed", "Round stopped", "A model call failed. Your move is still available to retry.",
                         complete=True, failed=True, fallbacks=fallbacks)
            raise
        finally:
            self.llm.call_json = original
            self.dm.evaluate = original_decision
            if original_rate:
                gm.rate = original_rate
            if original_roll:
                gm.roll_outcomes = original_roll


def set_models(sim, models):
    """Apply the UI's model choice (firm agents, judge) for the next round."""
    models = models or {}
    firm, judge = models.get("firm"), models.get("judge")
    for value in (firm, judge):
        if value is not None and value not in MODEL_IDS:
            raise ValueError("Unknown model.")
    apply_model_choice(sim.llm.cfg, firm, judge)


def get_session(session, mock, models=None, setup=None):
    if session in sessions:
        return sessions[session]
    directory = RUNS / ("ui_" + session)
    if (directory / "checkpoint.pkl").exists():   # resume after a server restart
        sim = Simulation.resume(str(directory))
        sim.__class__ = PlayerSimulation
        saved_setup = directory / "ui_setup.json"
        sim.ui_setup = ms.clean_setup(json.loads(saved_setup.read_text())) if saved_setup.exists() else ms.clean_setup({})
        sim.ui_params = ms.param_overrides(sim.ui_setup)
        completed = {}
        for path in sorted(directory.glob("ui_response_*.json")):
            saved = json.loads(path.read_text())
            completed[saved["month"]] = (tuple(saved["key"]), saved["response"])
        if len(completed) != len(sim.history):
            raise ValueError("The saved run could not be resumed. Start a new run.")
        if sim.llm.mock and not mock:   # a run started under --mock keeps going with the real models once the server runs without it
            sim.llm.mock = False
            sim.llm.cfg["api_key"] = load_config(None, {})["llm"].get("api_key")
    else:
        if any(directory.glob("round_*.json")):
            raise ValueError("This run was made before the dungeon master was wired in. Start a new run.")
        clean = ms.clean_setup(setup)
        overrides = json.loads(DM_CONFIG.read_text())
        deep_update(overrides, {"output_dir": str(RUNS), "export": False,
                                "llm": {"mock": mock, "max_tokens": 6000}, "strategy": {"decision_model": CALM},
                                "control": {"enabled": True}})   # no pauses: the control inbox only carries UI shocks
        cfg = ms.apply_setup_to_config(load_config(None, overrides), clean)
        sim = PlayerSimulation(cfg, run_id="ui_" + session)
        sim.ui_setup, sim.ui_params = clean, ms.param_overrides(clean)
        Path(sim.out_dir).mkdir(parents=True, exist_ok=True)
        (Path(sim.out_dir) / "ui_setup.json").write_text(json.dumps(clean))
        completed = {}
    set_models(sim, models)
    sim.ui_session = session
    sessions[session] = sim, completed
    return sessions[session]


def brief_companies(sim, month, response):
    path = Path(sim.out_dir) / f"briefing_{month:03d}.json"
    if path.exists():
        return json.loads(path.read_text())
    if sim.llm.mock:
        return {"briefing": "", "error": "Agent briefings require a live OpenRouter server."}

    def validate(value):
        text = value.get("briefing")
        if not isinstance(text, str) or not text.strip() or len(text) > 1500:
            raise ValueError("Expected a short briefing.")
        return {"briefing": text.strip()}

    context = {name: {**response["companies"][i], "profit": response["after"][i][2],
                      "market_share_percent": 100 * response["shares"][i]}
               for i, name in enumerate(("Vireon (Firm 1, F1)", "Eastern Competitor (Firm 2, F2)",
                                         "Western Newcomer (Firm 3, F3)"))}
    result, meta = sim.llm.call_json(
        "company_briefing",
        'Write a next-round market briefing in 3–4 short sentences, covering all firms and one trade-off for Vireon. '
        'Use only the supplied facts. Distinguish current results from next-month inputs. '
        'Use at most three decimal places and return JSON only with a string field called "briefing".',
        json.dumps({"round": month, "companies": context, "applied_effects": response["effects"]}),
        validate, {"briefing": "Briefing unavailable."})
    if meta.get("fallback"):
        return {"briefing": "", "error": "The agent briefing is unavailable. The company figures below are current."}
    result["cost"] = sim.llm.cost_usd
    path.write_text(json.dumps(result))
    return result


def advance(payload, mock):
    session = payload["session"]
    month = payload["round"]
    auto = payload.get("auto") is True
    move = "__auto__" if auto else payload["decision"].strip()
    mode = payload["mode"]
    budget = payload.get("budget")
    if budget is not None and (type(budget) not in (int, float) or not 0 <= budget <= 1000):
        raise ValueError("Budget must be between 0 and 1,000 EUR million.")
    if (not re.fullmatch(r"[a-f0-9-]{36}", session) or type(month) is not int or month < 1
            or not move or len(move.split()) > 60 or len(move) > 1000 or mode not in ("sample", "ev")):
        raise ValueError("Enter a decision of up to 60 words and 1,000 characters.")
    overrides = clean_overrides(payload.get("overrides"), auto)
    sim, completed = get_session(session, mock, payload.get("models"), payload.get("setup"))
    set_models(sim, payload.get("models"))
    if not auto and budget is None and month not in completed and payload.get("brief") is not True and payload.get("inspect") is not True:
        from sim.yardstick import parse_budget
        if parse_budget(None, move)[1] == "none":
            raise ValueError("Add a budget in EUR million (the Budget field, or e.g. '40M' in the text) so the "
                             "dungeon master can price the move. Use 0 to hold course.")
    if payload.get("brief") is True:
        if month not in completed:
            raise ValueError("Round not found.")
        return brief_companies(sim, month, completed[month][1])
    if payload.get("inspect") is True:
        if month not in completed:
            raise ValueError("Round not found.")
        return completed[month][1]
    if month in completed:
        previous, response = completed[month]
        if previous != (move, mode):
            raise ValueError("This month already ran with a different decision.")
        return response
    if month != len(completed) + 1:
        raise ValueError("The requested month is out of sequence.")
    rec = sim.step_with_move(None if auto else move, mode, budget, overrides)
    response = round_response(sim, completed, rec, mode)
    completed[month] = (move, mode), response
    (Path(sim.out_dir) / f"ui_response_{month:03d}.json").write_text(
        json.dumps({"month": month, "key": [move, mode], "response": response}, default=float))
    sim._checkpoint()
    return response


def clean_overrides(raw, auto):
    """Game-master moves for rival firms (F2, F3), or for every firm in an auto round."""
    if raw in (None, {}):
        return {}
    if not isinstance(raw, dict):
        raise ValueError("Game-master moves must be an object keyed by firm.")
    out = {}
    for firm, o in raw.items():
        if firm not in ("F1", "F2", "F3") or (firm == "F1" and not auto) or not isinstance(o, dict):
            raise ValueError("Game-master moves can set F2 and F3 (and F1 only in an agent round).")
        text = str(o.get("move", "")).strip()
        b = o.get("budget")
        if not text or len(text.split()) > 60 or len(text) > 1000:
            raise ValueError("Each game-master move needs up to 60 words.")
        if b is not None and (type(b) not in (int, float) or not 0 <= b <= 1000):
            raise ValueError("Budget must be between 0 and 1,000 EUR million.")
        out[firm] = {"move": text, "budget": b}
    return out


def effect_view(e):
    """One applied-or-proposed effect as the UI shows it: who, which input or stock, how, and why."""
    target = e.get("target")
    if target == "dm_funded":
        target = f"{e.get('input')} (funded €M)"
    elif target == "dm_cash":
        target = "cash (move cost)"
    return {"firm": e.get("firm_id") or "all", "market": e.get("market_id"), "target": target,
            "op": e.get("op"), "value": e.get("value"), "note": e.get("note", ""), "clipped": bool(e.get("clipped"))}


def round_response(sim, completed, rec, mode):
    month = rec["round"]
    market = rec["markets"]["M1"]
    after = [[market["prices"][i], market["quantities"][i], rec["profit"][firm]["total"]]
             for i, firm in enumerate(sim.firm_ids)]
    moves = [rec["moves"][firm]["move"] for firm in sim.firm_ids[1:]]
    scenarios = [
        {"title": scenario["title"], "impact": scenario["narrative"],
         "probability": rec["probabilities"][scenario["scenario_id"]], "moves": moves,
         "effects": [effect_view(e) for e in scenario.get("effects", [])],
         "rejected": len(scenario.get("rejected", [])),
         "rows": ms.effect_rows(sim, rec, scenario.get("effects", [])),
         "source": scenario.get("source"), "tail": scenario.get("tail", "none"),
         "preview": {firm: {"profit": p.get("delta_profit_from_x", 0) + p.get("one_off_money", 0),
                            "npv": p.get("delta_npv_horizon")}
                     for firm, p in (scenario.get("impact_preview") or {}).items()}}
        for scenario in rec["scenarios"]
    ]
    selected = next((i for i, s in enumerate(rec["scenarios"])
                     if s["scenario_id"] == rec["chosen_scenario"]), -1)
    response = {"after": after, "before": completed[month-1][1]["after"] if month > 1 else after,
                "shares": market["shares"], "scenarios": scenarios, "selected": selected,
                "ev": mode == "ev", "warning": rec.get("probability_warning"),
                "llmFallbacks": sum(bool(call.get("fallback")) for call in rec["llm_calls"])}

    response["companies"] = [
        {"cash": sim.state["firms"][firm]["stocks"]["cash"],
         "capacity": rec["x_next"][firm]["M1"]["capacity"],
         "utilisation": market["utilisation"][i],
         "appeal": rec["x_next"][firm]["M1"]["appeal"],
         "marginalCost": rec["x_next"][firm]["M1"]["marginal_cost"],
         "pending": sum(item["amount"] for item in sim.state["firms"][firm]["pending_wildcard"]
                        if item["round"] == month + 1)}
        for i, firm in enumerate(sim.firm_ids)
    ]
    response["effects"] = rec["applied"]["effects"]
    dm = rec.get("dm") or {}
    response["dm"] = {firm: {key: info.get(key) for key in ("paraphrase", "aim", "budget_eur_m", "level", "odds", "no_roll", "headroom", "roll", "coverage_for_odds", "modifiers", "list_budget", "rater")
                             if key in info}
                      for firm, info in (dm.get("moves") or {}).items()}
    response["events"] = [event.get("text") for event in ((rec.get("events") or {}).get("fired") or [])]
    response["dmOff"] = not sim.dm_on
    response["models"] = {"firm": sim.llm.model_for("firm:F2"), "judge": sim.llm.model_for("dm_narrator")}
    response["firms"], response["market"] = ms.firm_state(sim, rec)
    response["inference"] = {
        "llm": [{key: call[key] for key in ("role", "model", "attempts", "elapsed_s", "latency_s",
                                             "prompt_tokens", "completion_tokens", "cached_tokens",
                                             "cache_write_tokens", "fallback") if key in call}
                for call in rec["llm_calls"]],
        "decision": rec.get("decision_response", {}).get("inference", {}),
    }
    response["decision"] = rec["moves"]["F1"]["move"]
    response["moveSources"] = {f: m.get("source") for f, m in rec["moves"].items()}
    response["shocks"] = [shock_view(r) for r in (sim.ctl.applied_in_round(month) if sim.ctl else [])
                          if r.get("kind") in ("shock", "shock_end")]
    response["setup"] = {"calibrated": sim.ui_setup.get("calibrate", False) if hasattr(sim, "ui_setup") else False,
                         "eventsOff": sim.ui_setup.get("events_off", []) if hasattr(sim, "ui_setup") else []}
    return response


def shock_view(r):
    return {"id": r.get("id"), "kind": r.get("kind"), "target": r.get("target"), "firm": r.get("firm_id"),
            "op": r.get("op"), "value": r.get("value"), "duration": r.get("duration_rounds"),
            "headline": r.get("headline") or r.get("note") or "", "status": r.get("status"),
            "reason": r.get("reason"), "before": r.get("before"), "after": r.get("after")}


def start_state(payload, mock):
    """Each firm's inputs and stocks before month 1 (or before the next month), so the UI has numbers to show."""
    session = payload.get("session")
    if not isinstance(session, str) or not re.fullmatch(r"[a-f0-9-]{36}", session):
        raise ValueError("Unknown run.")
    sim, completed = get_session(session, mock, payload.get("models"), payload.get("setup"))
    m = sim.market_ids[0]
    firms = {}
    for f in sim.firm_ids:
        st = sim.state["firms"][f]["stocks"]
        firms[f] = {"x": {k: float(v) for k, v in sim.compute_x(f, m).items()},
                    "stocks": {"capacity": float(st["capacity"][m]), "knowledge": float(st["knowledge"]),
                               "customer_base": float(st["customer_base"][m]), "cash": float(st["cash"])}}
    return {"month": len(completed) + 1, "firms": firms}


def queue_shock(payload, mock):
    """Queue a manual shock for the start of the next round (through the control protocol's validation)."""
    session = payload.get("session")
    if not isinstance(session, str) or not re.fullmatch(r"[a-f0-9-]{36}", session):
        raise ValueError("Unknown run.")
    sim, completed = get_session(session, mock, payload.get("models"), payload.get("setup"))
    if not sim.ctl:
        raise ValueError("This run was started before shocks were wired in. Start a new run.")
    if payload.get("cancel"):
        errors = sim.ctl._accept({"kind": "cancel", "id": str(payload["cancel"])}, origin="live")
    else:
        shock = payload.get("shock")
        if not isinstance(shock, dict):
            raise ValueError("Missing shock.")
        allowed = {"target", "op", "value", "firm_id", "duration_rounds", "headline"}
        record = {k: v for k, v in shock.items() if k in allowed and v not in ("", None)}
        record.update(kind="shock", at="round_start", market_id="all")
        if len(str(record.get("headline", ""))) > 200:
            raise ValueError("Keep the headline under 200 characters.")
        errors = sim.ctl._accept(record, origin="live")
    sim.ctl._save_log()
    sim._checkpoint()
    if errors:
        raise ValueError("; ".join(errors))
    return {"queued": [shock_view(r) for r in sim.ctl.queue], "nextRound": len(completed) + 1}


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, content, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def send_json(self, status, value):
        self.reply(status, json.dumps(value).encode(), "application/json")

    def do_GET(self):
        if self.path.startswith("/api/progress?"):
            session = parse_qs(urlparse(self.path).query).get("session", [""])[0]
            if not re.fullmatch(r"[a-f0-9-]{36}", session):
                self.send_json(400, {"error": "Invalid session."})
                return
            with progress_lock:
                current = progress_by_session.get(session, {
                    "percent": None, "eta_seconds": None, "stage_eta_seconds": None,
                    "stage": "Starting", "detail": "Preparing the model pipeline…",
                    "complete": False, "failed": False, "fallbacks": 0,
                })
                current = progress_snapshot(current)
            self.send_json(200, current)
            return
        if self.path == "/api/models":
            self.send_json(200, {"models": MODELS, "default": MODELS[0]["id"]})
            return
        if self.path == "/api/setup":
            self.send_json(200, ms.setup_defaults(json.loads(DM_CONFIG.read_text())))
            return
        name = self.path.split("?")[0]
        if name in ("/sim", "/sim/"):   # the live sim UI, shown on its own or inside the demo page (?embed=1)
            self.reply(200, (UI / "index.html").read_bytes(), "text/html; charset=utf-8")
            return
        if name.startswith("/ui/") and re.fullmatch(r"/ui/[a-z0-9_-]+\.(css|js)", name) and (UI / name[4:]).is_file():
            kind = "text/css" if name.endswith(".css") else "text/javascript"
            self.reply(200, (UI / name[4:]).read_bytes(), kind + "; charset=utf-8")
            return
        if name in ("/", "/index.html", "/legacy", "/MarketSimulation.html"):   # the demo page, with the live sim embedded
            html = (ROOT / "MarketSimulation.html").read_bytes().replace(
                b'<meta name="round-endpoint" content="">',
                b'<meta name="round-endpoint" content="/api/round">', 1)
            self.reply(200, html, "text/html; charset=utf-8")
        else:
            self.send_json(404, {"error": "Page not found."})

    def do_POST(self):
        if self.path not in ("/api/round", "/api/shock", "/api/calibrate", "/api/start"):
            self.send_json(404, {"error": "Endpoint not found."})
            return
        if (self.headers.get("Origin") != f"http://{HOST}:{PORT}"
                or self.headers.get_content_type() != "application/json"):
            self.send_json(403, {"error": "Open the dashboard using its local server URL."})
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 65536:
                raise ValueError("Invalid request size.")
            payload = json.loads(self.rfile.read(size))
            with lock:
                if self.path == "/api/shock":
                    response = queue_shock(payload, self.server.mock)
                elif self.path == "/api/start":
                    response = start_state(payload, self.server.mock)
                elif self.path == "/api/calibrate":
                    response = ms.rerun_calibration()
                else:
                    response = advance(payload, self.server.mock)
        except AgentFailure as error:
            self.send_json(502, {"error": str(error)})
            return
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            self.send_json(400, {"error": str(error)})
            return
        except Exception as error:
            print(f"Round failed: {type(error).__name__}", flush=True)
            self.send_json(502, {"error": "SuperGut could not finish the round. Check the local services and retry."})
            return
        self.send_json(200, response)


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--mock", action="store_true", help="Use canned agents and local CALM scoring.")
    with ThreadingHTTPServer((HOST, PORT), Handler) as server:
        server.mock = args.parse_args().mock
        print(f"Market dashboard: http://{HOST}:{PORT}/", flush=True)
        server.serve_forever()
