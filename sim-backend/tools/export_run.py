"""Rebuild the demo output folder for an existing run: python tools/export_run.py runs/<run_id> [more run dirs]"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sim.export import export_run  # noqa: E402

for d in sys.argv[1:]:
    m = export_run(d, status="complete" if os.path.exists(os.path.join(d, "summary.json")) else "running")
    print(d, "->", os.path.join(d, "export"), json.dumps({k: m[k] for k in ("run_id", "rounds_completed", "status")}))
