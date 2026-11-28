"""Optional calibration mode (sim/calibration). Mock-only and network-free; the real-data test is
skipped when the Vireon CSVs are not available (they are not in the repository)."""
import math
import subprocess
import sys

import numpy as np
import pytest

from sim.calibration import data as cdata
from sim.calibration.fit import FIT_DEFAULT, evaluate, fill_synthetic, fit, noise_sd, run_calibration
from sim.calibration.model import DEFAULTS, PARAMS, replay, setup_market, solve_wedge
from sim.market import solve_market

TRUE = {"sigma": 3.4, "utilisation": 0.72, "rival_cost_ratio": 0.97, "churn_base_yr": 0.06, "churn_price_slope": 0.8}


def test_default_simulation_does_not_load_calibration():
    """Off by default: importing and configuring the sim never touches the calibration package."""
    code = ("import sys, sim; from sim import load_config; c = load_config(); "
            "assert 'sim.calibration' not in sys.modules; assert 'calibration' not in c; print('ok')")
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                       cwd=__file__.rsplit("/tests/", 1)[0])
    assert r.returncode == 0 and "ok" in r.stdout, r.stderr


def test_wedge_solver_equals_market_solver_without_wedge():
    c, w, K = [1.0, 1.1, 0.9], [1.0, 1.2, 0.8], [0.05, 0.06, 0.04]
    a = solve_wedge(c, w, K, 1.0, 0.5, [1, 1, 1], 3.3, 1.0, 10.0)
    b = solve_market({"c": c, "w": w, "K": K, "E": 1.0, "A0": 0.5}, 3.3, 1.0, 10.0)
    assert np.allclose(a["prices"], b["prices"], rtol=1e-7)


def test_base_market_is_a_nash_equilibrium_with_target_shares():
    th = dict(TRUE)
    b = setup_market(th, DEFAULTS, 0.77 - 0.017, 0.02)
    r = solve_wedge(b["c"], b["w"], b["K"], 1.0, b["A0"], b["tau"], th["sigma"], 1.0, 10.0)
    assert np.allclose(r["prices"], b["p"], rtol=1e-8)
    assert np.allclose(r["utilisation"], th["utilisation"], rtol=1e-7)
    assert abs(r["shares"][0] - 0.02) < 1e-9


def test_duty_raises_price_with_partial_pass_through():
    ds = cdata.synthetic_dataset()
    m = replay(TRUE, ds, separators=False)
    full = (0.77 - 0.017) / (0.77 - 0.15) - 1          # full pass-through of the 15% duty
    s = m["surcharge"][-1]
    assert 0 < s < full
    assert abs(m["surcharge"][5]) < 1e-12                    # one-month lag: May duty, June price
    assert m["us_margin"][5] < m["us_margin"][6]          # margin dips in the lag month


def test_parameter_recovery_from_model_output():
    """Identification check: fit the model to its own output on the case's exogenous paths."""
    ds = fill_synthetic(cdata.synthetic_dataset(), TRUE)
    f = fit(ds, starts=[np.array([PARAMS[k]["start"] for k in FIT_DEFAULT])])
    for k in ("sigma", "utilisation", "rival_cost_ratio", "churn_base_yr"):
        assert abs(f["theta"][k] - TRUE[k]) < 0.01 * max(1.0, abs(TRUE[k])), (k, f["theta"][k])
    assert f["loss"] < 1e-6


def test_report_writes_files(tmp_path):
    ds = fill_synthetic(cdata.synthetic_dataset(), TRUE)
    rep = run_calibration(ds=ds, out_dir=str(tmp_path), sensitivity=False)
    for name in ("calibration_report.json", "calibration_summary.md", "calibrated_overlay.json"):
        assert (tmp_path / name).exists()
    assert set(rep["test_errors"]) >= {"eu_margin", "us_margin", "surcharge", "rel_price", "renewals", "us_volume"}
    assert rep["overlay_config"]["demand"]["sigma"] == pytest.approx(TRUE["sigma"], abs=0.01)


@pytest.mark.skipif(cdata.find_data_dir() is None, reason="Vireon CSVs not available")
def test_real_data_reproduces_the_surcharge():
    """Pre-registered: the solver, fitted without the test year, gives the 12% US pump surcharge within 2 points."""
    ds = cdata.load_vireon()
    f = fit(ds)
    test, m = evaluate(f["theta"], ds, f["opt"], noise_sd(ds), cdata.TEST)
    assert abs(m["surcharge"][-1] - 0.12) < 0.02
    assert test["surcharge"]["rmse"] < 0.02
    assert 2.0 < f["theta"]["sigma"] < 6.0
