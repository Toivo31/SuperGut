"""Control a running simulation (docs/control-protocol.md). The run must have controls on (run.py --control,
--pause-at, --pause-every or --interventions).

  python ctl.py runs/<id> status
  python ctl.py runs/<id> pause [--at moves|review|round_start|round_end]
  python ctl.py runs/<id> view                       # what a human needs at the current pause
  python ctl.py runs/<id> move F1 "Open a US assembly line" --budget 20 [--rationale ...] [--round 6] [--at review]
  python ctl.py runs/<id> move all "Cut prices 5% to defend share" --budget 0
  python ctl.py runs/<id> shock tariff_pct set 15 --firm F1 [--market M1] [--duration 6] [--headline "..."] [--round 6]
  python ctl.py runs/<id> list                       # queued, applied and rejected records
  python ctl.py runs/<id> resume
"""
import argparse
import json
import os
import sys

from sim import control as C
from sim import shocks as S


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_dir")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    p = sub.add_parser("pause")
    p.add_argument("--at", choices=C.POINTS)
    sub.add_parser("resume")
    sub.add_parser("view")
    sub.add_parser("list")
    m = sub.add_parser("move")
    m.add_argument("firm", help="F1, F2, ... or all")
    m.add_argument("text")
    m.add_argument("--budget", type=float, default=0.0, help="EUR million")
    m.add_argument("--rationale", default="set by a human")
    m.add_argument("--round", type=int)
    m.add_argument("--at", choices=["moves", "review"])
    s = sub.add_parser("shock")
    s.add_argument("target", choices=S.EXO_SHOCK_TARGETS + S.FIRM_SHOCK_TARGETS)
    s.add_argument("op", choices=["set", "add", "mul"])
    s.add_argument("value", type=float)
    s.add_argument("--firm", help="F1, ... or all (needed for tariff_pct and firm inputs)")
    s.add_argument("--market", default="all")
    s.add_argument("--duration", type=int, help="rounds; exogenous targets only (default permanent)")
    s.add_argument("--headline")
    s.add_argument("--note")
    s.add_argument("--round", type=int)
    s.add_argument("--at", choices=C.POINTS)
    a = ap.parse_args(argv)
    st = C.read_status(a.run_dir)

    if a.cmd == "status":
        print(json.dumps(st or {"state": "unknown", "note": "no control/status.json yet (controls off or not started)"}, indent=1))
    elif a.cmd == "pause":
        C.request_pause(a.run_dir, a.at)
        print(f"pause requested{' at ' + a.at if a.at else ''}; the run stops at its next pause point")
    elif a.cmd == "resume":
        if st and st.get("exited"):
            C.request_resume(a.run_dir)
            print(f"this run exited at the pause; continue it with: python run.py --resume {a.run_dir}")
        else:
            print("resumed" if C.request_resume(a.run_dir) else "not paused (no pause file)")
    elif a.cmd == "view":
        if not st or st.get("state") != "paused":
            sys.exit("not paused")
        with open(os.path.join(a.run_dir, st["view"])) as fh:
            print(fh.read())
    elif a.cmd == "list":
        p = os.path.join(C.control_dir(a.run_dir), "interventions.json")
        print(open(p).read() if os.path.exists(p) else "{}")
    else:
        if a.cmd == "move":
            rec = {"kind": "move", "firm_id": "*" if a.firm == "all" else a.firm, "move": a.text,
                   "budget_eur_m": a.budget, "rationale": a.rationale}
        else:
            rec = {"kind": "shock", "target": a.target, "op": a.op, "value": a.value, "market_id": a.market}
            if a.firm:
                rec["firm_id"] = "*" if a.firm == "all" else a.firm
            for k, v in (("duration_rounds", a.duration), ("headline", a.headline), ("note", a.note)):
                if v is not None:
                    rec[k] = v
        if a.round:
            rec["round"] = a.round
        if a.at:
            rec["at"] = a.at
        if st:   # check now so mistakes show at once; the engine checks again when it applies the record
            _, errs = C.validate_record(rec, st["firm_ids"], st["market_ids"])
            if errs:
                sys.exit("rejected: " + "; ".join(errs))
        name = C.write_inbox(a.run_dir, [rec], a.cmd)
        print(f"queued {a.cmd} ({name}); it applies at the next point that accepts it"
              + (" (after resume)" if st and st.get("state") == "paused" else ""))


if __name__ == "__main__":
    main()
