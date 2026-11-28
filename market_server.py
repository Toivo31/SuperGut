"""Serve MarketSimulation.html and advance SuperGut rounds on loopback."""
import argparse
import copy
import json
import re
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "sim-backend"
sys.path.insert(0, str(BACKEND))

from sim import Simulation, load_config
from sim.effects import combine

CALM = "python:examples.decision_model.project_calm:ProjectCALM"
HOST, PORT = "127.0.0.1", 8766
RUNS = BACKEND / "runs"
sessions = {}
lock = threading.Lock()
progress_by_session = {}
progress_lock = threading.Lock()


def set_progress(session, percent, stage, detail, *, complete=False, failed=False,
                 model=None, fallbacks=0):
    if not session:
        return
    with progress_lock:
        progress_by_session[session] = {
            "percent": percent, "stage": stage, "detail": detail,
            "complete": complete, "failed": failed, "model": model,
            "fallbacks": fallbacks,
        }


class AgentFailure(Exception):
    pass


class PlayerSimulation(Simulation):
    def step_with_move(self, move, mode):
        original = self.llm.call_json
        original_decision = self.dm.evaluate
        prior = copy.deepcopy(self.state), copy.deepcopy(self.rng.bit_generator.state)
        self.cfg["strategy"]["apply_mode"] = mode
        session = getattr(self, "ui_session", None)
        firm_total = max(0, len(self.firm_ids) - 1)
        firm_done = 0
        fallbacks = 0
        counter_lock = threading.Lock()
        set_progress(session, 5, "Firm agents", f"Waiting for {firm_total} rival firm agents…")

        def with_player(role, system, user, validator, fallback):
            nonlocal firm_done, fallbacks
            if role == "firm:F1":
                return validator({"move": move, "rationale": "Player decision"}), {}
            if role.startswith("firm:"):
                set_progress(session, 5 + round(28 * firm_done / max(1, firm_total)),
                             "Firm agents", f"Rival firm agents: {firm_done} of {firm_total} complete")
            elif role == "generator":
                set_progress(session, 39, "Scenario generation", "The scenario model is drafting possible outcomes…",
                             fallbacks=fallbacks)
            elif role == "evaluator":
                set_progress(session, 59, "Effect evaluation", "The evaluator is checking scenario effects…",
                             fallbacks=fallbacks)
            result, meta = original(role, system, user, validator, fallback)
            if role.startswith("firm:"):
                with counter_lock:
                    firm_done += 1
                    if meta.get("fallback"):
                        fallbacks += 1
                    completed = firm_done
                    fallback_count = fallbacks
                set_progress(session, 5 + round(28 * completed / max(1, firm_total)),
                             "Firm agents", f"Rival firm agents: {completed} of {firm_total} complete",
                             fallbacks=fallback_count)
            elif meta.get("fallback"):
                with counter_lock:
                    fallbacks += 1
            if role in ("generator", "evaluator") and meta.get("fallback"):
                error = meta.get("error") or ""
                if error.startswith(("ProxyError", "ConnectionError", "ConnectTimeout")):
                    raise AgentFailure("OpenRouter is unreachable. Start the dashboard server from your Mac Terminal and retry.")
                raise AgentFailure(f"The OpenRouter {role} did not return a valid result. Retry this round.")
            return result, meta

        def track_decision(request):
            set_progress(session, 80, "Scenario scoring", "CALM is scoring the candidate scenarios…",
                         fallbacks=fallbacks)
            response = original_decision(request)
            set_progress(session, 92, "Applying outcome", "Validating scores and updating the market…",
                         fallbacks=fallbacks)
            return response

        self.llm.call_json = with_player
        self.dm.evaluate = track_decision
        count = len(self.history)
        try:
            rec = self.step()
            decision_response = rec.get("decision_response", {})
            decision_fallback = bool(decision_response.get("fallback_used"))
            diagnostics = {
                "llm_total": len(rec.get("llm_calls", [])),
                "llm_fallbacks": sum(bool(call.get("fallback")) for call in rec.get("llm_calls", [])),
                "decision_model": decision_response.get("model_id"),
                "decision_fallback": decision_fallback,
                "probability_warning": rec.get("probability_warning"),
            }
            set_progress(session, 100, "Round complete", "Model calls finished; market results are ready.",
                         complete=True, model=diagnostics["decision_model"],
                         fallbacks=diagnostics["llm_fallbacks"] + int(decision_fallback))
            rec["ui_model_diagnostics"] = diagnostics
            return rec
        except Exception:
            self.state, self.rng.bit_generator.state = prior
            del self.history[count:]
            set_progress(session, 100, "Round stopped", "A model call failed. Your move is still available to retry.",
                         complete=True, failed=True, fallbacks=fallbacks)
            raise
        finally:
            self.llm.call_json = original
            self.dm.evaluate = original_decision


def get_session(session, mock):
    if session in sessions:
        return sessions[session]
    cfg = load_config(None, {"output_dir": str(RUNS), "export": False,
                            "llm": {"mock": mock, "max_tokens": 2400}, "strategy": {"decision_model": CALM}})
    sim = PlayerSimulation(cfg, run_id="ui_" + session)
    sim.ui_session = session
    directory = Path(sim.out_dir)
    directory.mkdir(parents=True, exist_ok=True)
    completed = {}
    for path in sorted(directory.glob("round_*.json")):
        rec = json.loads(path.read_text())
        month = rec["round"]
        request = json.loads((directory / rec["decision_request_file"]).read_text())
        mode = request["apply_mode"]
        if month != len(completed) + 1:
            raise ValueError("The saved run is out of sequence.")
        sim.state["round"] = month
        sim.state["exogenous"] = rec["exogenous"]
        sim.state["last_results"] = {key: rec[key] for key in ("x", "markets", "profit")}
        sim._update_stocks(month, rec["markets"], rec["profit"])
        effects, chosen = combine(rec["scenarios"], rec["probabilities"], mode, sim.rng)
        if chosen != rec["chosen_scenario"]:
            raise ValueError("The saved run could not be resumed with this simulator configuration.")
        sim.apply_effects(month, effects)
        if rec["decision_response"].get("x_override"):
            sim._apply_x_override(rec["decision_response"]["x_override"])
        for firm in sim.firm_ids:
            sim.state["firms"][firm]["npv"] += rec["profit"][firm]["discounted"]
            sim.state["firms"][firm]["moves"].append({"round": month, **rec["moves"][firm]})
        sim._grow_exogenous()
        sim.history.append(rec)
        sim.llm.cost_usd = rec["llm_cost_usd_cumulative"]
        briefing = directory / f"briefing_{month:03d}.json"
        if briefing.exists():
            sim.llm.cost_usd = max(sim.llm.cost_usd, json.loads(briefing.read_text()).get("cost", 0))
        move = rec["moves"][sim.firm_ids[0]]["move"]
        completed[month] = (move, mode), round_response(sim, completed, rec, mode)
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
               for i, name in enumerate(("Vireon (F1)", "Firm 2 (F2)", "Firm 3 (F3)"))}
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
    move = payload["decision"].strip()
    mode = payload["mode"]
    if (not re.fullmatch(r"[a-f0-9-]{36}", session) or type(month) is not int or month < 1
            or not move or len(move.split()) > 60 or len(move) > 1000 or mode not in ("sample", "ev")):
        raise ValueError("Enter a decision of up to 60 words and 1,000 characters.")
    sim, completed = get_session(session, mock)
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
    rec = sim.step_with_move(move, mode)
    response = round_response(sim, completed, rec, mode)
    completed[month] = (move, mode), response
    return response


def round_response(sim, completed, rec, mode):
    month = rec["round"]
    market = rec["markets"]["M1"]
    after = [[market["prices"][i], market["quantities"][i], rec["profit"][firm]["total"]]
             for i, firm in enumerate(sim.firm_ids)]
    moves = [rec["moves"][firm]["move"] for firm in sim.firm_ids[1:]]
    scenarios = [
        {"title": scenario["title"], "impact": scenario["narrative"],
         "probability": rec["probabilities"][scenario["scenario_id"]], "moves": moves}
        for scenario in rec["scenarios"]
    ]
    selected = next((i for i, s in enumerate(rec["scenarios"])
                     if s["scenario_id"] == rec["chosen_scenario"]), -1)
    response = {"after": after, "before": completed[month-1][1]["after"] if month > 1 else after,
                "shares": market["shares"], "scenarios": scenarios, "selected": selected,
                "ev": mode == "ev", "warning": rec.get("probability_warning"),
                "llmFallbacks": sum(bool(call.get("fallback")) for call in rec["llm_calls"]),
                "modelDiagnostics": rec.get("ui_model_diagnostics", {
                    "llm_total": len(rec.get("llm_calls", [])),
                    "llm_fallbacks": sum(bool(call.get("fallback")) for call in rec.get("llm_calls", [])),
                    "decision_model": (rec.get("decision_response") or {}).get("model_id"),
                    "decision_fallback": bool((rec.get("decision_response") or {}).get("fallback_used")),
                    "probability_warning": rec.get("probability_warning"),
                })}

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
    return response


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
                    "percent": 2, "stage": "Starting", "detail": "Preparing the model pipeline…",
                    "complete": False, "failed": False, "model": None, "fallbacks": 0,
                })
            self.send_json(200, current)
            return
        if self.path in ("/", "/MarketSimulation.html"):
            html = (ROOT / "MarketSimulation.html").read_bytes().replace(
                b'<meta name="round-endpoint" content="">',
                b'<meta name="round-endpoint" content="/api/round">', 1)
            self.reply(200, html, "text/html; charset=utf-8")
        else:
            self.send_json(404, {"error": "Page not found."})

    def do_POST(self):
        if self.path != "/api/round":
            self.send_json(404, {"error": "Endpoint not found."})
            return
        if (self.headers.get("Origin") != f"http://{HOST}:{PORT}"
                or self.headers.get_content_type() != "application/json"):
            self.send_json(403, {"error": "Open the dashboard using its local server URL."})
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 8192:
                raise ValueError("Invalid request size.")
            payload = json.loads(self.rfile.read(size))
            with lock:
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
