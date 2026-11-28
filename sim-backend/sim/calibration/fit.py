"""Weighted least squares fit of the price layer on Dec 2024 - Nov 2025, frozen test on Dec 2025 - Nov 2026.

Loss = sum over moment groups g of (1/n_g) * sum_t ((model_t - data_t) / sd_g)^2.
Each group counts equally, and sd_g is the data's own noise in that series (see noise_sd).
This is diagonal weighting, not the 'optimal' GMM matrix: with 12 months the optimal matrix
is badly estimated and biases the fit (Altonji and Segal 1996).
"""
import copy
import json
import math
import os
import time

import numpy as np
from scipy.optimize import least_squares

from .data import TEST, TRAIN, load_vireon
from .model import DEFAULTS, FIT_DEFAULT, PARAMS, _replay_line as _line, replay

GROUPS = ["eu_margin", "us_margin", "surcharge", "rel_price", "renewals"]   # fitted moments
CROSS_CHECKS = ["us_volume"]                                                # reported, never fitted
LABELS = {
    "eu_margin": "Non-US equipment gross margin (level)",
    "us_margin": "US pump margin path (after duty and commission)",
    "surcharge": "US pump list-price surcharge (response to duty)",
    "rel_price": "US pump price vs local rivals",
    "renewals": "US service-contract renewal rate (quarterly)",
    "us_volume": "US pump units (index, cross-check only)",
}
PRE_TARIFF = [0, 1, 2, 3, 4]   # Dec 2024 - Apr 2025


def noise_sd(ds):
    """Measurement noise per group, from the fit window only (no test data used)."""
    def sd(x, idx, floor):
        v = np.asarray(x, float)[idx]
        v = v[~np.isnan(v)]
        return max(float(np.std(v, ddof=1)) if len(v) > 1 else floor, floor)
    ren = [r for r in ds["renewals"] if r["end"] in TRAIN and not math.isnan(r["rate"])]
    rbar = np.mean([r["rate"] for r in ren]) if ren else 0.95
    nbar = np.mean([r["n"] for r in ren]) if ren else 18
    return {
        "eu_margin": sd(ds["eu_margin"], TRAIN, 0.002),
        "us_margin": sd(ds["us_margin"], PRE_TARIFF, 0.003),
        "surcharge": 0.01,            # list prices are exact; 1 point = the step size Vireon uses
        "rel_price": sd(ds["rel_price"], PRE_TARIFF, 0.003),
        "renewals": max(math.sqrt(rbar * (1 - rbar) / nbar), 0.02),   # binomial, ~18 contracts a quarter
    }


def _pairs(ds, model, g, window):
    """(model, data) pairs of group g inside the window, NaN data dropped."""
    if g == "renewals":
        pr = [(m, r["rate"]) for m, r in zip(model["renewals"], ds["renewals"]) if r["end"] in window]
    else:
        pr = [(model[g][t], ds[g][t]) for t in window]
    pr = [(a, b) for a, b in pr if not (math.isnan(b) or math.isnan(a))]
    return np.array([a for a, _ in pr]), np.array([b for _, b in pr])


def _free(opt):
    return list(opt.get("free", FIT_DEFAULT))


def _vec(x, opt):
    return {k: float(v) for k, v in zip(_free(opt), x)}


def residuals(x, ds, opt, sd, groups=GROUPS, window=TRAIN):
    m = replay(_vec(x, opt), ds, opt, separators=False)
    out = []
    for g in groups:
        a, b = _pairs(ds, m, g, window)
        if len(a):
            out.append((a - b) / sd[g] / math.sqrt(len(a)))
    return np.concatenate(out)


def fit(ds, opt=None, starts=None, sd=None):
    opt = {**DEFAULTS, **(opt or {})}
    sd = sd or noise_sd(ds)
    free = _free(opt)
    lo = np.array([PARAMS[k]["bounds"][0] for k in free])
    hi = np.array([PARAMS[k]["bounds"][1] for k in free])
    x0 = np.array([PARAMS[k]["start"] for k in free])
    starts = starts if starts is not None else [x0, lo + 0.25 * (hi - lo), lo + 0.6 * (hi - lo)]
    best = None
    for s in starts:
        r = least_squares(residuals, np.clip(s, lo + 1e-6, hi - 1e-6), bounds=(lo, hi), args=(ds, opt, sd),
                          diff_step=1e-5, x_scale="jac", xtol=1e-10, ftol=1e-10, max_nfev=400)
        if best is None or r.cost < best.cost:
            best = r
    theta = _vec(best.x, opt)
    return {"theta": theta, "loss": float(2 * best.cost), "x": best.x, "jac": best.jac, "sd": sd, "opt": opt,
            "at_bound": [k for k, v, l, h in zip(free, best.x, lo, hi) if min(v - l, h - v) < 1e-4 * (h - l)]}


def standard_errors(f, ds):
    """Sandwich covariance for diagonal-weighted LS, in standardised (z) units where Var(z) = I.
    Parameters sitting on a bound are held fixed (their SE is reported as None)."""
    free = _free(f["opt"])
    lo = np.array([PARAMS[k]["bounds"][0] for k in free]); hi = np.array([PARAMS[k]["bounds"][1] for k in free])
    keep = [i for i, k in enumerate(free) if k not in f["at_bound"]]
    r0 = residuals(f["x"], ds, f["opt"], f["sd"])
    J = np.zeros((len(r0), len(keep)))
    for j, i in enumerate(keep):
        h = 1e-4 * max(abs(f["x"][i]), 1e-2)
        sgn = 1.0 if f["x"][i] + h <= hi[i] else -1.0
        x1 = f["x"].copy(); x1[i] += sgn * h
        J[:, j] = (residuals(x1, ds, f["opt"], f["sd"]) - r0) / (sgn * h)
    m = replay(f["theta"], ds, f["opt"], separators=False)
    a = np.concatenate([np.full(k, 1.0 / k) for k in (len(_pairs(ds, m, g, TRAIN)[0]) for g in GROUPS) if k])
    Jz = J / np.sqrt(a)[:, None]
    A = np.diag(a)
    bread = np.linalg.pinv(Jz.T @ A @ Jz)
    cov = bread @ (Jz.T @ A @ A @ Jz) @ bread
    se_k = np.sqrt(np.maximum(np.diag(cov), 0))
    with np.errstate(invalid="ignore", divide="ignore"):
        corr = np.nan_to_num(cov / np.outer(se_k, se_k))
    sv = np.linalg.svd(np.sqrt(A) @ Jz, compute_uv=False)
    se = {k: None for k in free}
    for j, i in enumerate(keep):
        se[free[i]] = float(se_k[j])
    return {"se": se, "corr": {"params": [free[i] for i in keep], "matrix": corr.round(3).tolist()},
            "condition_number": float(sv[0] / max(sv[-1], 1e-300))}


def evaluate(theta, ds, opt, sd, window):
    """Error per moment group in data units and in noise units, plus a naive benchmark
    (mean of the last 3 fit-window months carried forward) for the test window."""
    m = replay(theta, ds, opt)
    rows = {}
    for g in GROUPS + CROSS_CHECKS:
        if g == "us_volume":
            data = np.asarray(ds["us_units"], float)
            base = np.nanmean(data[PRE_TARIFF])
            d_idx = data / base
            a = np.array([m["us_volume_idx"][t] / np.mean(m["us_volume_idx"][PRE_TARIFF]) for t in window])
            b = d_idx[window]
            ok = ~np.isnan(b)
            a, b = a[ok], b[ok]
            rows[g] = {"n": int(len(a)), "rmse": float(np.sqrt(np.mean((a - b) ** 2))), "bias": float(np.mean(a - b)),
                       "corr": float(np.corrcoef(a, b)[0, 1]) if len(a) > 2 and np.std(a) > 0 else None,
                       "model_mean": float(np.mean(a)), "data_mean": float(np.mean(b))}
            continue
        a, b = _pairs(ds, m, g, window)
        row = {"n": int(len(a)), "rmse": float(np.sqrt(np.mean((a - b) ** 2))), "bias": float(np.mean(a - b)),
               "rmse_in_sd": float(np.sqrt(np.mean(((a - b) / sd[g]) ** 2))),
               "model_mean": float(np.mean(a)), "data_mean": float(np.mean(b))}
        if window is TEST or window == TEST:
            if g == "renewals":
                last = [r["rate"] for r in ds["renewals"] if r["end"] in TRAIN][-1:]
                naive = float(np.mean(last))
            else:
                naive = float(np.nanmean(np.asarray(ds[g], float)[TRAIN[-3:]]))
            row["naive_rmse"] = float(np.sqrt(np.mean((naive - b) ** 2)))
        rows[g] = row
    return rows, m


def _series(x):
    return [None if (v is None or (isinstance(v, float) and math.isnan(v))) else round(float(v), 5) for v in x]


def bootstrap(f, ds, n, seed=0):
    """Parametric bootstrap: redraw the fit-window moments as fitted model + N(0, sd_g) noise, refit
    from the point estimate, and keep the parameters and the frozen test-window predictions."""
    rng = np.random.default_rng(seed)
    m = replay(f["theta"], ds, f["opt"], separators=False)
    thetas, preds = [], []
    for _ in range(n):
        d2 = copy.deepcopy(ds)
        for g in GROUPS:
            if g == "renewals":
                for i, r in enumerate(d2["renewals"]):
                    if r["end"] in TRAIN and not math.isnan(r["rate"]):
                        r["rate"] = m["renewals"][i] + rng.normal(0, f["sd"][g])
                continue
            for t in TRAIN:
                if not math.isnan(d2[g][t]):
                    d2[g][t] = m[g][t] + rng.normal(0, f["sd"][g])
        fb = fit(d2, f["opt"], starts=[f["x"]], sd=f["sd"])
        thetas.append([fb["theta"][k] for k in _free(f["opt"])])
        pb = replay(fb["theta"], ds, f["opt"], separators=True)
        preds.append({g: [float(pb[g][t]) for t in TEST] for g in ("us_margin", "surcharge", "rel_price",
                                                                     "sep_nash_surcharge", "sep_nash_margin")})
    th = np.array(thetas)
    band = lambda x: {"p05": np.percentile(x, 5, axis=0).round(5).tolist(),
                      "p95": np.percentile(x, 95, axis=0).round(5).tolist()}
    return {"n": n, "params": {k: band(th[:, i]) for i, k in enumerate(_free(f["opt"]))},
            "test_predictions": {g: band(np.array([p[g] for p in preds])) for g in preds[0]}}


def run_calibration(data_dir=None, out_dir=None, n_boot=0, opt=None, ds=None, sensitivity=True):
    t0 = time.time()
    ds = ds or load_vireon(data_dir)
    opt = {**DEFAULTS, **(opt or {})}
    f = fit(ds, opt)
    se = standard_errors(f, ds)
    train, _ = evaluate(f["theta"], ds, opt, f["sd"], TRAIN)
    test, m = evaluate(f["theta"], ds, opt, f["sd"], TEST)
    rep = {
        "mode": "strategy_off_price_layer", "data_source": ds["source"],
        "fit_window": [ds["months"][TRAIN[0]], ds["months"][TRAIN[-1]]],
        "test_window": [ds["months"][TEST[0]], ds["months"][TEST[-1]]],
        "theta": f["theta"], "se": se["se"], "corr": se["corr"], "param_order": _free(opt),
        "condition_number": se["condition_number"], "at_bound": f["at_bound"],
        "loss": f["loss"], "noise_sd": f["sd"], "fixed": opt,
        "fit_errors": train, "test_errors": test,
        "series": {"months": ds["months"],
                   **{f"model_{k}": _series(m[k]) for k in ("eu_margin", "us_margin", "surcharge", "rel_price",
                                                             "us_volume_idx", "us_utilisation", "churn_yr",
                                                             "sep_nash_surcharge", "sep_nash_margin",
                                                             "sep_hold_margin", "sep_capacity_mult", "sep_utilisation")},
                   **{f"data_{k}": _series(ds[k]) for k in ("eu_margin", "us_margin", "surcharge", "rel_price",
                                                            "us_units", "sep_margin", "duty_pump", "duty_sep",
                                                            "fx", "rival_idx", "brno_us_hours")},
                   "renewals": [{"quarter": r["quarter"], "data": r["rate"], "model": round(v, 5),
                                 "window": "fit" if r["end"] in TRAIN else "test"}
                                for r, v in zip(ds["renewals"], m["renewals"])]},
    }
    rep["separator_counterfactual"] = separator_counterfactual(f["theta"], ds, opt)
    if sensitivity:
        sens = {}
        for name, o in {"rho_5": {"rho": 5.0}, "rho_20": {"rho": 20.0}, "fx_exposure_1": {"fx_exposure": 1.0},
                        "no_price_lag": {"price_lag_months": 0},
                        "rho_fitted": {"free": FIT_DEFAULT + ["rho"]}}.items():
            o2 = {**opt, **o}
            x0 = [fs_ for fs_ in f["x"]] + ([opt["rho"]] if "rho" in _free(o2) else [])
            fs = fit(ds, o2, starts=[np.array(x0)])
            te, _ = evaluate(fs["theta"], ds, o2, f["sd"], TEST)
            sens[name] = {"change": o, "theta": fs["theta"], "fit_loss": fs["loss"],
                          "se": standard_errors(fs, ds)["se"] if name == "rho_fitted" else None,
                          "test_rmse_in_sd": {g: te[g]["rmse_in_sd"] for g in GROUPS}}
        rep["sensitivity"] = sens
    if n_boot:
        rep["bootstrap"] = bootstrap(f, ds, n_boot)
    rep["overlay_config"] = overlay_config(f["theta"])
    rep["runtime_s"] = round(time.time() - t0, 1)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, "calibration_report.json"), "w") as fh:
            json.dump(rep, fh, indent=1, default=float)
        with open(os.path.join(out_dir, "calibrated_overlay.json"), "w") as fh:
            json.dump(rep["overlay_config"], fh, indent=1)
        with open(os.path.join(out_dir, "calibration_summary.md"), "w") as fh:
            fh.write(summary_md(rep))
    return rep


def separator_counterfactual(theta, ds, opt):
    """What the solver would do on US separators at the 15% duty (from Nov 2026), with no price lag,
    at full Brno staffing and at the November Brno hours. Vireon actually held separator prices."""
    hours_nov = float(np.asarray(ds["brno_us_hours"], float)[-1])
    out = {}
    for name, cap in {"full_staffing": 1.0, "brno_hours_nov_2026": min(1.0, hours_nov / opt["brno_full_hours"])}.items():
        d2 = {**ds, "months": ["base", "x"], "fx": np.array([1.0, 1.0]), "rival_idx": np.array([1.0, 1.0])}
        r = _line(theta, {**opt, "price_lag_months": 0}, d2, np.array([0.02, 0.15]), np.array([1.0, cap]),
                  ds["vireon_us_share"])
        out[name] = {"capacity_mult": round(cap, 4), "nash_surcharge": float(r["price_idx"][1] - 1),
                     "nash_margin": float(r["margin"][1]), "hold_price_margin": float(r["margin_hold"][1]),
                     "base_margin": float(r["margin"][0]), "utilisation_at_nash": float(r["u"][1])}
    return out


def overlay_config(theta):
    """Optional config overlay for run.py --config, never applied automatically. Only the two
    well-identified parameters the main sim has a slot for. Read docs/calibration.md first: the main
    sim models a tariff as a cost add-on without the distributor commission, so with this overlay its
    10% cost-shock pass-through drops (that shock test was tuned at 60% utilisation)."""
    return {"_note": "Calibration overlay (strategy-off fit, Dec 2024 - Nov 2025). Optional: run.py --config. "
                     "See docs/calibration.md before using; churn is not included (weakly identified).",
            "demand": {"sigma": round(theta["sigma"], 4)},
            "base_firm": {"target_utilisation": round(theta["utilisation"], 4)}}


def summary_md(rep):
    L = [f"# Calibration summary ({rep['fit_window'][0]} to {rep['fit_window'][1]} fit, "
         f"{rep['test_window'][0]} to {rep['test_window'][1]} test)", "",
         "| Parameter | Estimate | SE | Note |", "|---|---|---|---|"]
    for k in rep["param_order"]:
        v, s = rep["theta"][k], rep["se"][k]
        note = "at bound" if k in rep["at_bound"] else ("weakly identified" if s > 0.5 * max(abs(v), 1e-9) else "")
        L.append(f"| {k} | {v:.4f} | {'n/a' if s is None else f'{s:.4f}'} | {note} |")
    L += ["", f"Condition number of the weighted Jacobian (free, interior parameters): {rep['condition_number']:.1f}", "",
          "| Moment | Fit RMSE | Test RMSE | Test RMSE / noise | Naive test RMSE | Test bias |",
          "|---|---|---|---|---|---|"]
    for g in GROUPS:
        a, b = rep["fit_errors"][g], rep["test_errors"][g]
        L.append(f"| {LABELS[g]} | {a['rmse']:.4f} | {b['rmse']:.4f} | {b['rmse_in_sd']:.2f} | "
                 f"{b.get('naive_rmse', float('nan')):.4f} | {b['bias']:+.4f} |")
    for k, s in rep.get("separator_counterfactual", {}).items():
        L.append("")
        L.append(f"Separators at 15% duty, {k}: solver surcharge {s['nash_surcharge']:.1%}, margin {s['nash_margin']:.1%} "
                 f"vs {s['hold_price_margin']:.1%} if list prices are held (base {s['base_margin']:.1%})")
    v = rep["test_errors"]["us_volume"]
    L += ["", f"Cross-check, US pump units index (test): model mean {v['model_mean']:.3f}, data mean "
          f"{v['data_mean']:.3f}, corr {v['corr'] if v['corr'] is None else round(v['corr'], 2)}"]
    if "sensitivity" in rep:
        L += ["", "| Sensitivity | sigma | utilisation | fit loss | worst test RMSE/noise |", "|---|---|---|---|---|"]
        L.append(f"| baseline | {rep['theta']['sigma']:.3f} | {rep['theta']['utilisation']:.3f} | {rep['loss']:.3f} | "
                 f"{max(rep['test_errors'][g]['rmse_in_sd'] for g in GROUPS):.2f} |")
        for k, s in rep["sensitivity"].items():
            L.append(f"| {k} | {s['theta']['sigma']:.3f} | {s['theta']['utilisation']:.3f} | {s['fit_loss']:.3f} | "
                     f"{max(s['test_rmse_in_sd'].values()):.2f} |")
    return "\n".join(L) + "\n"


def fill_synthetic(ds, theta, opt=None, noise=None, seed=0):
    """Replace the moments in ds with the model's own output at theta (plus optional N(0, noise_g) draws).
    Used for the parameter-recovery test: if the fit cannot recover theta from its own output, the
    moments do not identify it."""
    opt = {**DEFAULTS, **(opt or {})}
    d2 = copy.deepcopy(ds)
    m = replay(theta, d2, opt, separators=False)
    rng = np.random.default_rng(seed)
    for g in ("eu_margin", "us_margin", "surcharge", "rel_price"):
        d2[g] = np.array(m[g], float) + (rng.normal(0, noise[g], len(m[g])) if noise else 0.0)
    for r, v in zip(d2["renewals"], m["renewals"]):
        r["rate"] = v + (rng.normal(0, noise["renewals"]) if noise else 0.0)
    d2["us_units"] = np.array(m["us_volume_idx"], float) * 300
    return d2
