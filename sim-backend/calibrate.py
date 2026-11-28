"""Optional calibration mode: strategy layer off, fit the price layer to the Vireon case data.

    python calibrate.py --data-dir /path/to/vireon-data [--bootstrap 30] [--fit-rho] [--no-sensitivity]

Fits on Dec 2024 - Nov 2025, predicts Dec 2025 - Nov 2026 without refitting, and writes
runs/calibration/<id>/{calibration_report.json, calibration_summary.md, calibrated_overlay.json}.
Nothing here changes the default simulation. The overlay is only used if you pass it to
run.py --config yourself. Method and limits: docs/calibration.md.
"""
import argparse
import os
import time

from sim.calibration.fit import FIT_DEFAULT, run_calibration, summary_md

ap = argparse.ArgumentParser()
ap.add_argument("--data-dir", help="folder with the Vireon CSVs (or set VIREON_DATA_DIR)")
ap.add_argument("--out", help="output folder (default runs/calibration/<timestamp>)")
ap.add_argument("--bootstrap", type=int, default=0, help="parametric bootstrap draws for uncertainty bands (~10 s each)")
ap.add_argument("--fit-rho", action="store_true", help="also fit the capacity-curve steepness rho (ridge with utilisation)")
ap.add_argument("--fx-exposure", type=float, help="rival EUR cost elasticity to USD/EUR (default 0: no FX signal in data)")
ap.add_argument("--price-lag", type=int, help="months between a duty change and Vireon's list-price response (default 1)")
ap.add_argument("--no-sensitivity", action="store_true", help="skip the sensitivity refits (faster)")
a = ap.parse_args()

opt = {}
if a.fit_rho: opt["free"] = FIT_DEFAULT + ["rho"]
if a.fx_exposure is not None: opt["fx_exposure"] = a.fx_exposure
if a.price_lag is not None: opt["price_lag_months"] = a.price_lag
out = a.out or os.path.join("runs", "calibration", time.strftime("%Y%m%d-%H%M%S"))
rep = run_calibration(a.data_dir, out, n_boot=a.bootstrap, opt=opt, sensitivity=not a.no_sensitivity)
print(summary_md(rep))
print(f"wrote {out}/ in {rep['runtime_s']} s")
