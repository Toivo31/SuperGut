"""Check that Project CALM really decides the scenarios, and is not being replaced by a silent fallback.

The simulator never stops when the decision model fails: it uses the fallback (uniform or code priors) and
writes a warning. So "it ran" does not prove CALM was used. This tool checks the run log.

Three modes (run from sim-backend/):

  python tools/verify_calm.py --mock              # no Mac needed: fake /predict server, mock LLMs, 3 rounds
  python tools/verify_calm.py --url http://127.0.0.1:8765/predict   # the real service on the Mac
  python tools/verify_calm.py --run runs/<run_id>  # inspect a run that already happened

Exit code 0 = every round used CALM. 1 = at least one round fell back (or the service is unreachable).
"""
import argparse
import hashlib
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import Request, urlopen

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

BRIDGE = "python:examples.decision_model.project_calm:ProjectCALM"
CHARS_PER_TOKEN = 3.0          # conservative for dense JSON (Qwen tokenizer gives roughly 3-4 chars per token)


# ------------------------------------------------------------------ mock CALM service
def mock_scores(choices):
    """Deterministic, non-uniform scores from the choice text, so a CALM answer differs from any fallback."""
    w = [1 + int(hashlib.sha256(c.encode()).hexdigest()[:4], 16) % 9 for c in choices]
    return [x / sum(w) for x in w]


class MockCALM:
    """Mimics mac_inference/server.py: POST /predict -> {"probabilities": [[...]], "bundle_id": ...};
    400 {"error": ...} on a bad payload or an input over the token limit (the real service rejects, never truncates)."""

    def __init__(self, max_tokens=1536, bundle_id="mock-base-30m", fail=False):
        self.max_tokens, self.bundle_id, self.fail = max_tokens, bundle_id, fail
        self.requests, self.answers = [], []
        outer = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def send_json(self, value, status=200):
                body = json.dumps(value).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_POST(self):
                if self.path != "/predict":
                    return self.send_json({"error": "not found"}, 404)
                try:
                    d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                    outer.requests.append(d)
                    if outer.fail:
                        raise ValueError("simulated service error")
                    ctx, qs = d["context"], d["questions"]
                    if not isinstance(ctx, str) or not qs:
                        raise ValueError("bad payload")
                    out = []
                    for q in qs:
                        n = (len(ctx) + len(q["question"]) + max(len(c) for c in q["choices"])) / CHARS_PER_TOKEN
                        if n > outer.max_tokens:
                            raise ValueError(f"input of ~{int(n)} tokens exceeds the bundle limit {outer.max_tokens}")
                        out.append(mock_scores(q["choices"]))
                    outer.answers.append(out)
                    self.send_json({"probabilities": out, "bundle_id": outer.bundle_id})
                except (ValueError, KeyError, TypeError) as e:
                    self.send_json({"error": str(e)}, 400)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}/predict"

    def __enter__(self):
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *a):
        self.server.shutdown()
        self.server.server_close()


# ------------------------------------------------------------------ checks
def ping(url, timeout=120):
    """One tiny request, as in docs/project-calm.md. Returns (ok, message)."""
    body = json.dumps({"context": "A person is walking.", "questions": [
        {"question": "Which description fits?", "choices": ["Someone is moving.", "Nobody is moving."]}]}).encode()
    try:
        with urlopen(Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST"),
                     timeout=timeout) as r:
            d = json.load(r)
        p = d["probabilities"][0]
        return True, f"service answered: bundle {d.get('bundle_id')}, scores {[round(x, 3) for x in p]}"
    except Exception as e:  # noqa: BLE001
        return False, f"service not reachable at {url}: {type(e).__name__}: {str(e)[:200]}"


def context_tokens(request_file):
    """Rough token count of the context the bridge builds from one decision request."""
    with open(request_file) as fh:
        req = json.load(fh)
    ctx = json.dumps({"state": req["state"], "strategic_moves": {k: {"move": v.get("move")} for k, v in
                                                                 req.get("strategic_moves", {}).items()},
                      "horizon": "next month"}, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return int(len(ctx) / CHARS_PER_TOKEN)


def check_run(run_dir, token_limit=1536):
    """Read runs/<id>/export/rounds.json. Returns (ok, report lines, per-round rows)."""
    path = os.path.join(run_dir, "export", "rounds.json")
    if not os.path.exists(path):
        return False, [f"no {path}: run the export first (python tools/export_run.py {run_dir})"], []
    with open(path) as fh:
        rounds = json.load(fh)
    rows, lines = [], []
    for r in rounds:
        mid = r.get("decision_model_id") or ""
        calm = mid.startswith("project-calm") and not r.get("decision_model_fallback_used")
        req = os.path.join(run_dir, f"decision_round_{r['round']:03d}_request.json")
        tok = context_tokens(req) if os.path.exists(req) else None
        rows.append({"round": r["round"], "calm": calm, "model_id": mid, "tokens": tok,
                     "warning": r.get("probability_warning")})
    n_calm = sum(x["calm"] for x in rows)
    lines.append(f"{run_dir}: {n_calm} of {len(rows)} rounds decided by CALM")
    for x in rows:
        tag = "CALM    " if x["calm"] else "FALLBACK"
        tk = f"~{x['tokens']} tok" if x["tokens"] is not None else ""
        lines.append(f"  round {x['round']:>3}  {tag}  {x['model_id']:<28} {tk}"
                     + (f"\n      warning: {x['warning']}" if x["warning"] else ""))
    big = [x for x in rows if x["tokens"] and x["tokens"] > token_limit]
    if big:
        lines.append(f"  note: {len(big)} round(s) have a context near or over the {token_limit}-token limit; "
                     "the service rejects those and the round falls back")
    return bool(rows) and n_calm == len(rows), lines, rows


def run_sim(url, rounds, out_dir, dm=False, run_id="calm_check"):
    """A short sim with mock LLMs (no cost) whose decision model is the CALM bridge pointed at url."""
    from sim import Simulation, load_config
    os.environ["PROJECT_CALM_URL"] = url
    ov = {"llm": {"mock": True}, "rounds": rounds, "output_dir": out_dir,
          "strategy": {"decision_model": BRIDGE, "decision_model_enabled": True}}
    if dm:
        ov["dm"] = {"enabled": True}
    sim = Simulation(load_config(None, ov), run_id=run_id)
    sim.run()
    return os.path.join(out_dir, run_id), sim


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--mock", action="store_true", help="fake CALM server (no Mac needed)")
    g.add_argument("--url", help="the real service, e.g. http://127.0.0.1:8765/predict")
    g.add_argument("--run", help="an existing run folder, e.g. runs/<run_id>")
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--dm", action="store_true", help="also switch the DM on")
    ap.add_argument("--out", default=os.path.join("runs", "_calm_check"))
    ap.add_argument("--token-limit", type=int, default=1536, help="the CALM bundle's input limit (1536 for broad-step400)")
    a = ap.parse_args(argv)

    if a.run:
        ok, lines, _ = check_run(a.run, a.token_limit)
    elif a.mock:
        with MockCALM(max_tokens=a.token_limit) as m:
            run_dir, _ = run_sim(m.url, a.rounds, a.out, a.dm)
            ok, lines, _ = check_run(run_dir, a.token_limit)
            lines.insert(0, f"mock CALM server got {len(m.requests)} request(s)")
    else:
        up, msg = ping(a.url)
        print(msg)
        if not up:
            print("RESULT: FAIL (start the service: python -m mac_inference serve ...)")
            return 1
        run_dir, _ = run_sim(a.url, a.rounds, a.out, a.dm)
        ok, lines, _ = check_run(run_dir, a.token_limit)
    print("\n".join(lines))
    print("RESULT: PASS, CALM decided every round" if ok else
          "RESULT: FAIL, some rounds used the fallback (see warnings above)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
