"""Human controls (docs/control-protocol.md): pause points, human moves, exogenous shocks.

Everything here is off unless `cfg["control"]["enabled"]` is true. The engine calls
`Controller.point(sim, t, at)` at four points per round; the controller pauses if asked, reads the
run's control inbox, and returns the intervention records due at that point. The engine applies them
(moves through the same DM pricing as LLM moves, shocks to exogenous variables or firm inputs) and
reports the outcome back with `Controller.done()`.

Files under runs/<id>/control/ (the protocol a CLI, a UI server or a person editing files uses):
  pause            exists = pause at the next point (content: optional JSON {"at": "<point>"})
  inbox/*.json     records (one or a list) waiting to be read; written to a temp name then renamed
  applied/ rejected/   inbox files after reading (rejected ones carry the reasons)
  status.json      current state, round and point
  view_rNNN_<at>.json  what a human needs to decide at a pause
  interventions.json   every record so far: queued, applied, rejected

The controller holds only plain data, so it pickles with the checkpoint.
"""
import copy
import datetime as dt
import json
import os
import time

POINTS = ["round_start", "moves", "review", "round_end"]
EXO_SHOCK_TARGETS = ["tariff_pct", "input_cost_index", "fx_usd_per_eur", "interest_rate_pct_yr",
                     "growth_pct_yr", "expenditure"]
FIRM_SHOCK_TARGETS = ["marginal_cost", "appeal", "capacity", "market_access", "fixed_cost", "wildcard"]
ACCEPTS = {"round_start": ["shock"], "moves": ["move", "shock"], "review": ["move", "shock"], "round_end": ["shock"]}
PROTOCOL, PROTOCOL_VERSION = "supergut-sim-control", "1.0"
ENGINE_FIELDS = ("status", "reason", "origin", "applied_round", "applied_at", "before", "after", "source",
                 "queued_at", "expanded_from", "result", "late")


class PauseExit(Exception):
    """Raised at a round boundary in pause_mode 'exit': the checkpoint is saved, resume with run.py --resume."""


def now_iso():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def control_dir(run_dir):
    return os.path.join(run_dir, "control")


def _write_json_atomic(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(obj, fh, indent=1, default=float)
    os.replace(tmp, path)


def parse_point(s):
    """'6:moves' -> (6, 'moves')."""
    r, _, at = str(s).partition(":")
    at = at or "moves"
    if at not in POINTS:
        raise ValueError(f"unknown pause point {at!r}; use one of {POINTS}")
    return int(r), at


# ------------------------------------------------------------------ record validation (shared with CLI and server)
def validate_record(rec, firm_ids, market_ids, dm_on=True, limits=None, revenue=None):
    """Return (clean_records, errors). A record with firm_id '*' expands to one record per firm."""
    errs = []
    if not isinstance(rec, dict):
        return [], ["record is not a JSON object"]
    r = {k: v for k, v in rec.items() if k not in ENGINE_FIELDS}
    kind = r.get("kind")
    if kind not in ("move", "shock"):
        errs.append("kind must be 'move' or 'shock'")
        return [], errs
    if "round" in r and r["round"] not in (None, "next"):
        try:
            r["round"] = int(r["round"])
            if r["round"] < 1:
                errs.append("round must be >= 1")
        except (TypeError, ValueError):
            errs.append("round must be an integer or 'next'")
    else:
        r["round"] = None   # live: earliest point that accepts it
    at = r.get("at")
    if at is not None and at not in POINTS:
        errs.append(f"at must be one of {POINTS}")
    if at is not None and kind not in ACCEPTS.get(at, []):
        errs.append(f"a {kind} cannot be applied at {at} (allowed: {[p for p in POINTS if kind in ACCEPTS[p]]})")
    fid = r.get("firm_id", "*" if kind == "move" else None)
    if fid not in (None, "*") and fid not in firm_ids:
        errs.append(f"unknown firm_id {fid!r}; firms are {firm_ids} or '*'")
    if kind == "move":
        if not dm_on:
            errs.append("human moves need dm.enabled = true (the legacy evaluator does not price moves)")
        mv = str(r.get("move", "")).strip()
        if not mv:
            errs.append("move text is empty")
        b = r.get("budget_eur_m", 0)
        try:
            b = float(b)
            if b < 0:
                errs.append("budget_eur_m must be >= 0")
        except (TypeError, ValueError):
            errs.append("budget_eur_m must be a number (EUR million)")
        r.update(move=mv, budget_eur_m=b if not isinstance(b, str) else 0.0,
                 rationale=str(r.get("rationale", "set by a human"))[:300], skip_llm=bool(r.get("skip_llm", True)))
    else:
        tg = r.get("target")
        if tg not in EXO_SHOCK_TARGETS + FIRM_SHOCK_TARGETS:
            errs.append(f"target must be one of {EXO_SHOCK_TARGETS + FIRM_SHOCK_TARGETS}")
        op = r.get("op", "set")
        if op not in ("set", "add", "mul"):
            errs.append("op must be set, add or mul")
        r["op"] = op
        try:
            r["value"] = float(r.get("value"))
        except (TypeError, ValueError):
            errs.append("value must be a number")
        m = r.get("market_id", "all")
        if m != "all" and m not in market_ids:
            errs.append(f"unknown market_id {m!r}; markets are {market_ids} or 'all'")
        r["market_id"] = m
        if tg in FIRM_SHOCK_TARGETS and fid in (None,):
            errs.append(f"a {tg} shock needs a firm_id (or '*')")
        if tg == "tariff_pct" and fid is None:
            fid = "*"
        if tg in EXO_SHOCK_TARGETS and tg != "tariff_pct":
            fid = None   # a market-wide variable: one record, not one per firm
        d = r.get("duration_rounds")
        if d is not None:
            try:
                d = int(d)
                if d < 1:
                    errs.append("duration_rounds must be >= 1 or null")
            except (TypeError, ValueError):
                errs.append("duration_rounds must be an integer or null")
            if tg in FIRM_SHOCK_TARGETS:
                errs.append("firm-input shocks are permanent, like outside events; duration_rounds is only for exogenous targets")
        r["duration_rounds"] = d
        if tg == "wildcard" and not errs:
            note = str(r.get("note") or r.get("headline") or "")
            lim = limits or {}
            if len(note.split()) < lim.get("wildcard_note_min_words", 3):
                errs.append("a wildcard shock needs a note or headline naming its cause (3+ words)")
            cap = lim.get("wildcard_abs_max_months_revenue", 0.25) * (revenue or 0)
            if revenue and abs(r["value"]) > cap + 1e-9:
                errs.append(f"wildcard above the cap of EUR {cap:.1f}M (0.25 months of revenue)")
            if op != "add":
                errs.append("a wildcard shock is one-off money: use op 'add'")
        if not errs and tg in ("input_cost_index", "fx_usd_per_eur") and op == "set" and r["value"] <= 0:
            errs.append(f"{tg} must stay above 0")
    if errs:
        return [], errs
    r["firm_id"] = fid
    if fid == "*":
        out = []
        for f in firm_ids:
            x = dict(r, firm_id=f, expanded_from="*")
            if r.get("id"):
                x["id"] = f"{r['id']}:{f}"
            out.append(x)
        return out, []
    return [r], []


# ------------------------------------------------------------------ client side (CLI and server use these)
def write_inbox(run_dir, records, tag="rec"):
    d = os.path.join(control_dir(run_dir), "inbox")
    os.makedirs(d, exist_ok=True)
    name = f"{time.time_ns()}_{tag}.json"
    _write_json_atomic(os.path.join(d, name), records)
    return name


def request_pause(run_dir, at=None):
    _write_json_atomic(os.path.join(control_dir(run_dir), "pause"), {"at": at, "requested_at": now_iso()})


def request_resume(run_dir):
    p = os.path.join(control_dir(run_dir), "pause")
    if os.path.exists(p):
        os.remove(p)
        return True
    return False


def request_stop(run_dir):
    _write_json_atomic(os.path.join(control_dir(run_dir), "stop"), {"requested_at": now_iso()})
    request_resume(run_dir)   # a paused run must wake up to stop


def read_status(run_dir):
    p = os.path.join(control_dir(run_dir), "status.json")
    if not os.path.exists(p):
        return None
    with open(p) as fh:
        return json.load(fh)


# ------------------------------------------------------------------ engine side
class Controller:
    def __init__(self, ccfg, out_dir, firm_ids, market_ids, dm_on, limits=None, revenue=None, rounds_total=None):
        self.cfg = ccfg
        self.out_dir = out_dir
        self.dir = control_dir(out_dir)
        self.firm_ids, self.market_ids, self.dm_on = list(firm_ids), list(market_ids), dm_on
        self.limits, self.revenue, self.rounds_total = limits or {}, revenue, rounds_total
        self.mode = ccfg.get("pause_mode", "wait")
        self.poll_s = float(ccfg.get("poll_s", 0.5))
        self.pause_at = {parse_point(p) for p in ccfg.get("pause_at", [])}
        self.pause_every = set(ccfg.get("pause_every", []))
        self.queue = []      # validated records waiting for their point
        self.log = []        # every record handled: applied or rejected (rejected inbox files too)
        self.temps = []      # temporary exogenous shocks to undo: {"until_round", "market", "target", "firm_id", "delta"}
        self.news = []       # headlines: {"round", "headline"}
        self.pos = (0, -1)   # last point reached: (round, index in POINTS)
        self.n = 0
        os.makedirs(os.path.join(self.dir, "inbox"), exist_ok=True)
        for rec in ccfg.get("interventions", []) or []:
            self._accept(rec, origin="plan")
        self._save_log()

    # --- bookkeeping
    def _accept(self, rec, origin):
        if isinstance(rec, dict) and rec.get("kind") == "cancel":   # remove a queued record (and its '*' copies)
            cid = str(rec.get("id", ""))
            gone = [r for r in self.queue if r["id"] == cid or r["id"].startswith(cid + ":")]
            for r in gone:
                self.queue.remove(r)
                self.log.append({**r, "status": "cancelled"})
            return [] if gone else [f"no queued record with id {cid!r}"]
        recs, errs = validate_record(rec, self.firm_ids, self.market_ids, self.dm_on, self.limits, self.revenue)
        if errs:
            self.log.append({**(rec if isinstance(rec, dict) else {"raw": rec}), "origin": origin,
                             "status": "rejected", "reason": "; ".join(errs)})
            return errs
        for r in recs:
            self.n += 1
            r.setdefault("id", f"iv-{self.n:03d}")
            r["origin"], r["queued_at"] = origin, list(self.pos)
            if r["round"] is not None and (r["round"], POINTS.index(r.get("at") or self._default_at(r))) <= self.pos:
                if origin == "plan":
                    self.log.append({**r, "status": "rejected", "reason": "point already passed"})
                    continue
                r["round"], r["at"] = None, None   # a live record for a passed point: next point that accepts it
            self.queue.append(r)
        return []

    @staticmethod
    def _default_at(r):
        return "moves" if r["kind"] == "move" else "round_start"

    def _save_log(self):
        _write_json_atomic(os.path.join(self.dir, "interventions.json"),
                           {"queued": self.queue, "handled": self.log})
        _write_json_atomic(os.path.join(self.out_dir, "interventions_applied.json"),
                           [self.replay_record(r) for r in self.log
                            if r.get("status") == "applied" and r.get("kind") in ("move", "shock")])

    @staticmethod
    def replay_record(r):
        """An applied record as a plan entry (actual round and point), for --interventions replays."""
        out = {k: v for k, v in r.items() if k not in ENGINE_FIELDS}
        out["round"], out["at"] = r["applied_round"], r["applied_at"]
        return out

    def _status(self, state, t, at, **extra):
        st = {"protocol": PROTOCOL, "protocol_version": PROTOCOL_VERSION, "run_id": os.path.basename(self.out_dir),
              "state": state, "round": t, "rounds_total": self.rounds_total, "at": at,
              "accepts": ACCEPTS.get(at, []), "firm_ids": self.firm_ids, "market_ids": self.market_ids,
              "pause_mode": self.mode, "queued": len(self.queue), "updated_at": now_iso(), "pid": os.getpid(), **extra}
        _write_json_atomic(os.path.join(self.dir, "status.json"), st)
        return st

    def finish(self, state, t=None):
        self._status(state, t if t is not None else self.pos[0], None)

    def _read_inbox(self):
        d = os.path.join(self.dir, "inbox")
        if not os.path.isdir(d):
            return
        for name in sorted(n for n in os.listdir(d) if n.endswith(".json")):
            p = os.path.join(d, name)
            try:
                with open(p) as fh:
                    data = json.load(fh)
                if isinstance(data, list):
                    recs = data
                elif isinstance(data, dict) and isinstance(data.get("records"), list):
                    recs = data["records"]
                else:
                    recs = [data]
                errs = []
                for rec in recs:
                    e = self._accept(rec, origin="live")
                    errs += e
            except Exception as e:  # noqa: BLE001 - bad input never stops the run
                errs = [f"unreadable: {type(e).__name__}: {e}"]
                self.log.append({"raw_file": name, "origin": "live", "status": "rejected", "reason": errs[0]})
            sub = "rejected" if errs else "applied"
            os.makedirs(os.path.join(self.dir, sub), exist_ok=True)
            os.replace(p, os.path.join(self.dir, sub, name))
            if errs:
                _write_json_atomic(os.path.join(self.dir, sub, name + ".reason.json"), {"errors": errs})

    def _pause_requested(self, t, at):
        if (t, at) in self.pause_at or at in self.pause_every:
            return True
        p = os.path.join(self.dir, "pause")
        if not os.path.exists(p):
            return False
        try:
            with open(p) as fh:
                want = (json.load(fh) or {}).get("at")
        except Exception:  # noqa: BLE001 - an empty or hand-written file means "pause anywhere"
            want = None
        return want in (None, at)

    # --- the hook
    def point(self, sim, t, at, view_extra=None):
        """Called by the engine at each pause point. Returns the records due here (validated, one firm each)."""
        self.pos = (t, POINTS.index(at))
        self._read_inbox()
        if self._pause_requested(t, at):
            self._pause(sim, t, at, view_extra)
        due, keep = [], []
        for r in list(self.queue):   # records whose point has passed (e.g. after a resume)
            if r["round"] is not None and (r["round"], POINTS.index(r.get("at") or self._default_at(r))) < self.pos:
                r["round"], r["at"], r["late"] = None, None, True   # applies at the next point that accepts it
        for r in self.queue:
            r_at = r.get("at")
            if r["round"] is None:   # live without a round: first point that accepts its kind (and its 'at')
                ok = at in ACCEPTS and r["kind"] in ACCEPTS[at] and r_at in (None, at)
            else:
                ok = r["round"] == t and (r_at or self._default_at(r)) == at
            (due if ok else keep).append(r)
        self.queue = keep
        self._save_log()
        self._status("running", t, at)
        return due

    def _pause(self, sim, t, at, view_extra):
        # a preset pause becomes a pause file, so every way of resuming is the same: remove the file
        p = os.path.join(self.dir, "pause")
        if not os.path.exists(p):
            _write_json_atomic(p, {"at": at, "requested_at": now_iso(), "preset": True})
        view_name = f"view_r{t:03d}_{at}.json"
        try:
            view = sim.control_view(t, at, view_extra)
        except Exception as e:  # noqa: BLE001
            view = {"round": t, "at": at, "error": f"view unavailable: {type(e).__name__}: {e}"}
        _write_json_atomic(os.path.join(self.dir, view_name), view)
        self.pause_at.discard((t, at))
        if self.mode == "exit":
            if at != "round_end":
                # exit only at a round boundary, where the checkpoint is complete; wait here instead
                pass
            else:
                self._status("paused", t, at, paused_since=now_iso(), view=f"control/{view_name}", exited=True)
                raise PauseExit(f"paused at round {t} {at}; add records, then run.py --resume {self.out_dir}")
        self._status("paused", t, at, paused_since=now_iso(), view=f"control/{view_name}", exited=False)
        while os.path.exists(p):
            time.sleep(self.poll_s)
            self._read_inbox()
            self._save_log()
        self._read_inbox()

    def done(self, rec, status, reason=None, **result):
        """The engine reports how a record ended."""
        t, i = self.pos
        entry = {**rec, "status": status, "applied_round": t, "applied_at": POINTS[i], "source": "human", **result}
        if reason:
            entry["reason"] = reason
        self.log.append(entry)
        self._save_log()
        return entry

    def stop_requested(self):
        return os.path.exists(os.path.join(self.dir, "stop"))

    def after_resume(self, t_done):
        """A run resumed from a checkpoint after round t_done: that round's end has passed; lift the pause."""
        self.pos = (t_done, POINTS.index("round_end"))
        request_resume(self.out_dir)
        self._read_inbox()
        self._save_log()

    def applied_in_round(self, t):
        return [r for r in self.log if r.get("applied_round") == t]

    def headlines(self, t):
        return [n["headline"] for n in self.news if n["round"] == t]

    def copy_for_view(self):
        return copy.deepcopy({"queued": self.queue})
