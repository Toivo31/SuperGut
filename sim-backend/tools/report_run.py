"""CLI for the automated run report (sim/report.py).

  python tools/report_run.py runs/<run_id>            # writes runs/<run_id>/export/report.html
  python tools/report_run.py runs/<run_id> --out x.html
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from sim.report import main  # noqa: E402

if __name__ == "__main__":
    main()
