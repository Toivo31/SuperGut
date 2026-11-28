"""HTTP control API for a UI (docs/control-protocol.md, section 5). Standard library only.

  python serve.py [--port 8765] [--host 127.0.0.1] [--runs-dir runs]

The server starts simulations as child processes (run.py) and steers them only through each run's
control folder, so the CLI (ctl.py), this API and hand-written files all behave the same. If the server
stops, runs keep going; restart it and it picks them up from their folders.
"""
import argparse
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from sim import control as C

HERE = os.path.dirname(os.path.abspath(__file__))
RUN_ID_RE = re.compile(r"^[A-Za-z0-9_.-]{1,80}$")
RECORD_ROUTES = {"moves": "move", "shocks": "shock"}   # POST /runs/<id>/<route> -> record kind


class Runs:
    """Child processes started by this server, and status reading for any run folder."""

    def __init__(self, runs_dir):
        self.dir = os.path.abspath(runs_dir)
        self.procs = {}
        self.lock = threading.Lock()

    def path(self, run_id):
        if not RUN_ID_RE.match(run_id or ""):
            raise ApiError(400, "bad_run_id", "run ids use letters, digits, . _ - only")
        return os.path.join(self.dir, run_id)

    def spawn(self, run_id, args):
        log = open(os.path.join(self.path(run_id), "process.log"), "a")
        p = subprocess.Popen([sys.executable, os.path.join(HERE, "run.py"), *args], cwd=HERE,
                             stdout=log, stderr=subprocess.STDOUT)
        with self.lock:
            self.procs[run_id] = p
        return p

    def start(self, body):
        run_id = body.get("run_id") or time.strftime("ui_%Y%m%dT%H%M%S", time.gmtime())
        d = self.path(run_id)
        if os.path.exists(d):
            raise ApiError(409, "run_exists", f"run {run_id} already exists")
        os.makedirs(d)
        cfg = dict(body.get("config") or {})
        cfg["output_dir"] = self.dir
        if body.get("rounds"):
            cfg["rounds"] = int(body["rounds"])
        if "mock" in body:
            cfg.setdefault("llm", {})["mock"] = bool(body["mock"])
        if "dm" in body:
            cfg.setdefault("dm", {})["enabled"] = bool(body["dm"])
        c = cfg.setdefault("control", {})
        c["enabled"] = True
        for k in ("pause_at", "pause_every", "pause_mode", "interventions"):
            if body.get(k) is not None:
                c[k] = body[k]
        req = os.path.join(d, "start_request.json")
        with open(req, "w") as fh:
            json.dump(cfg, fh, indent=1)
        self.spawn(run_id, ["--config", req, "--run-id", run_id])
        return run_id

    def alive(self, run_id, st):
        p = self.procs.get(run_id)
        if p is not None:
            return p.poll() is None
        pid = (st or {}).get("pid")
        if not pid:
            return False
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False

    def status(self, run_id):
        d = self.path(run_id)
        if not os.path.isdir(d):
            raise ApiError(404, "no_run", f"no run {run_id}")
        st = C.read_status(d)
        p = self.procs.get(run_id)
        if st is None:
            if p is not None and p.poll() is None:
                return {"protocol": C.PROTOCOL, "protocol_version": C.PROTOCOL_VERSION, "run_id": run_id, "state": "starting"}
            state = "failed" if p is not None else "unknown"
            return {"protocol": C.PROTOCOL, "protocol_version": C.PROTOCOL_VERSION, "run_id": run_id, "state": state,
                    "note": "no control status (run started without controls?)"}
        st = dict(st)
        if st["state"] in ("running", "paused") and not st.get("exited") and not self.alive(run_id, st):
            st["state"] = "failed"
        if st["state"] == "running" and os.path.exists(os.path.join(C.control_dir(d), "pause")):
            st["state"] = "pausing"
        man = os.path.join(d, "export", "manifest.json")
        if os.path.exists(man):
            st["export_updated"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(os.path.getmtime(man)))
        return st

    def list(self):
        out = []
        if os.path.isdir(self.dir):
            for name in sorted(os.listdir(self.dir), reverse=True):
                if os.path.isdir(os.path.join(self.dir, name)) and RUN_ID_RE.match(name):
                    try:
                        out.append(self.status(name))
                    except ApiError:
                        pass
        return out


class ApiError(Exception):
    def __init__(self, code, error, message):
        super().__init__(message)
        self.code, self.error, self.message = code, error, message


def make_handler(runs):
    class H(BaseHTTPRequestHandler):
        server_version = "supergut-sim-control/1.0"

        def log_message(self, fmt, *args):  # quieter
            sys.stderr.write("%s %s\n" % (self.command, self.path))

        def _cors(self):
            o = self.headers.get("Origin") or ""
            if re.match(r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$", o):
                self.send_header("Access-Control-Allow-Origin", o)
                self.send_header("Vary", "Origin")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")

        def _send(self, code, obj=None, raw=None, ctype="application/json"):
            body = raw if raw is not None else json.dumps(obj, indent=1, default=float).encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self._cors()
            self.end_headers()
            self.wfile.write(body)

        def _body(self):
            n = int(self.headers.get("Content-Length") or 0)
            if not n:
                return {}
            try:
                return json.loads(self.rfile.read(n))
            except json.JSONDecodeError as e:
                raise ApiError(400, "bad_json", str(e))

        def do_OPTIONS(self):
            self.send_response(204)
            self._cors()
            self.end_headers()

        def do_GET(self):
            self._route("GET")

        def do_POST(self):
            self._route("POST")

        def do_DELETE(self):
            self._route("DELETE")

        def _route(self, method):
            try:
                parts = [p for p in urlparse(self.path).path.split("/") if p]
                code, obj, raw, ctype = self._dispatch(method, parts)
                self._send(code, obj, raw, ctype)
            except ApiError as e:
                self._send(e.code, {"error": e.error, "message": e.message})
            except Exception as e:  # noqa: BLE001
                self._send(500, {"error": "internal", "message": f"{type(e).__name__}: {e}"})

        def _dispatch(self, method, parts):
            J = lambda code, obj: (code, obj, None, "application/json")   # noqa: E731
            if parts == ["runs"]:
                if method == "GET":
                    return J(200, {"runs": runs.list()})
                if method == "POST":
                    rid = runs.start(self._body())
                    return J(201, {"run_id": rid, "status_url": f"/runs/{rid}/status"})
            if len(parts) >= 3 and parts[0] == "runs":
                rid, act = parts[1], parts[2]
                d = runs.path(rid)
                st = runs.status(rid)
                if method == "GET" and act == "status":
                    return J(200, st)
                if method == "POST" and act == "pause":
                    at = self._body().get("at")
                    if at is not None and at not in C.POINTS:
                        raise ApiError(400, "bad_point", f"at must be one of {C.POINTS}")
                    self._need_live(st)
                    C.request_pause(d, at)
                    return J(202, runs.status(rid))
                if method == "POST" and act == "resume":
                    if st["state"] != "paused":
                        raise ApiError(409, "not_paused", f"run is {st['state']}")
                    if st.get("exited"):
                        C.request_resume(d)
                        runs.spawn(rid, ["--resume", d])
                    else:
                        C.request_resume(d)
                    return J(202, {**runs.status(rid), "state": "resuming"})
                if method == "POST" and act == "stop":
                    self._need_live(st)
                    C.request_stop(d)
                    return J(202, runs.status(rid))
                if method == "GET" and act == "view":
                    if st["state"] != "paused":
                        raise ApiError(409, "not_paused", f"run is {st['state']}")
                    with open(os.path.join(d, st["view"])) as fh:
                        return J(200, json.load(fh))
                if method == "POST" and act in RECORD_ROUTES:
                    self._need_live(st)
                    b = self._body()
                    recs = b if isinstance(b, list) else b.get(act) if isinstance(b.get(act), list) else [b]
                    kind = RECORD_ROUTES[act]
                    ok, bad = [], []
                    for r in recs:
                        r = {**r, "kind": kind}
                        _, errs = C.validate_record(r, st.get("firm_ids") or [], st.get("market_ids") or [])
                        (bad if errs else ok).append({**r, "errors": errs} if errs else r)
                    if ok:
                        C.write_inbox(d, ok, act)
                    return J(200, {"accepted": ok, "rejected": bad,
                                   "note": "applies at the next point that accepts it" + (" (after resume)" if st["state"] == "paused" else "")})
                if act == "interventions":
                    p = os.path.join(C.control_dir(d), "interventions.json")
                    if method == "GET":
                        with open(p) if os.path.exists(p) else _empty() as fh:
                            return J(200, json.load(fh))
                    if method == "DELETE" and len(parts) == 4:
                        self._need_live(st)
                        C.write_inbox(d, [{"kind": "cancel", "id": parts[3]}], "cancel")
                        return J(202, {"cancel_requested": parts[3], "note": "check GET interventions for the result"})
                if method == "GET" and act == "export" and len(parts) == 4:
                    name = parts[3]
                    if "/" in name or name.startswith(".") or not re.match(r"^[A-Za-z0-9_.-]+$", name):
                        raise ApiError(400, "bad_file", "plain file names only")
                    p = os.path.join(d, "export", name)
                    if not os.path.isfile(p):
                        raise ApiError(404, "no_file", f"no export file {name}")
                    ctype = {"json": "application/json", "csv": "text/csv", "html": "text/html"}.get(
                        name.rsplit(".", 1)[-1], "application/octet-stream")
                    with open(p, "rb") as fh:
                        return 200, None, fh.read(), ctype
            raise ApiError(404, "no_route", f"{method} /{'/'.join(parts)}")

        @staticmethod
        def _need_live(st):
            if st["state"] in ("complete", "failed", "stopped", "unknown"):
                raise ApiError(409, "run_finished", f"run is {st['state']}")

    return H


class _empty:
    def __enter__(self):
        import io
        return io.StringIO('{"queued": [], "handled": []}')

    def __exit__(self, *a):
        return False


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--runs-dir", default=os.path.join(HERE, "runs"))
    a = ap.parse_args(argv)
    os.makedirs(a.runs_dir, exist_ok=True)
    srv = ThreadingHTTPServer((a.host, a.port), make_handler(Runs(a.runs_dir)))
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    print(f"supergut control API on http://{a.host}:{a.port}  (runs in {a.runs_dir})", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    srv.server_close()


if __name__ == "__main__":
    main()
