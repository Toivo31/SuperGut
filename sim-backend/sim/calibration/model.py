"""Strategy-off replay of the price layer on the case's exogenous paths.

Same economics as sim/market.py (CES with an outside option, soft capacity cap
mc = c (1 + kappa u^rho), Bertrand-Nash), with two additions the US market needs:

* an ad valorem wedge tau_i on revenue: Vireon sells US equipment delivered duty paid at
  list price p, Harbor Ridge keeps a 23% commission and duty is charged on list value,
  so Vireon keeps tau = 0.77 - duty per euro of list price (data README, "How the numbers
  fit together"). Rivals are local US makers with no duty: tau = 1. With tau = 1 for
  every firm this is exactly market.solve_market (tested).
* months: Vireon resets US list prices on last month's duty (price_lag_months = 1), rival
  costs follow their observed list-price index, capacity grows with the market so that
  growth moves volume but not prices.

Markets in the replay:
  EU   n_eu symmetric firms (Vireon's non-US equipment), no shocks -> constant margin
  US   Vireon pumps + n_rivals local rivals, real duty path (1.7% -> 11.7% -> 15%)
  SEP  US separators, test-window counterfactual only (duty 2% -> 5% -> 15%, Brno hours)
"""
import math

import numpy as np
from scipy.optimize import brentq

from ..market import shares_quantities, var_cost

# Fitted parameters, their bounds and starting values.
PARAMS = {
    "sigma":              {"start": 3.3, "bounds": (1.5, 10.0)},   # CES elasticity of substitution
    "utilisation":        {"start": 0.65, "bounds": (0.30, 0.97)}, # base output / capacity (soft cap)
    "rival_cost_ratio":   {"start": 1.0, "bounds": (0.6, 1.5)},    # rival unit cost / Vireon's pre-tariff effective cost
    "churn_base_yr":      {"start": 0.06, "bounds": (0.0, 0.5)},   # service-contract churn at the pre-tariff price gap
    "churn_price_slope":  {"start": 0.3, "bounds": (0.0, 5.0)},    # extra churn per log point of price gap vs base
    "rho":                {"start": 10.0, "bounds": (2.0, 30.0)},  # capacity-curve steepness (optional, see FIT_DEFAULT)
}
FIT_DEFAULT = ["sigma", "utilisation", "rival_cost_ratio", "churn_base_yr", "churn_price_slope"]

# Fixed ("set") parameters with their source. Not fitted: see docs/calibration.md.
DEFAULTS = {
    "kappa": 1.0,                 # config capacity_curve.kappa (lit, Besanko et al. 2010 style)
    "rho": 10.0,                  # config capacity_curve.rho; on a ridge with utilisation (profiled)
    "commission": 0.23,           # data: Harbor Ridge commission, constant 23% of list
    "n_rivals": 3,                # data: Tallgrass, Keelson, Bramwell in us_pipeline_deals
    "rival_share": 0.10,          # assumption: only moves rival markups, absorbed by rival_cost_ratio
    "eu_n": 3, "eu_share": 0.05,  # config n_firms, demand.share_per_firm
    "price_lag_months": 1,        # data: duty May -> surcharge June, duty Sep -> surcharge Oct
    "fx_exposure": 0.0,           # rival EUR cost ~ (fx0/fx)^e; data shows no FX signal (sensitivity run e=1)
    "access_elasticity": 0.30,    # config stocks.customer_access_elasticity
    "brno_full_hours": 480.0,     # data: 'fully staffed' reading 2026-09-14
    "brno_from_month": "2026-09", # data: decision brno-assembly adopted 2026-09-01
}


def _foc_price(tau, c, s, u, sigma, kappa, rho):
    eps = sigma - (sigma - 1.0) * s
    return c * (1 + kappa * u ** rho) / (tau * (1 - 1 / eps))


def solve_wedge(c, w, K, E, A0, tau, sigma, kappa, rho, p_start=None, tol=1e-12, max_iter=200):
    """Bertrand-Nash with revenue wedges: firm i maximises tau_i p_i q_i - VC_i(q_i).
    Best responses solve the first-order condition tau p (1 - 1/eps) = mc(q) with brentq
    (eps = sigma - (sigma - 1) s_i), iterated Gauss-Seidel until prices stop moving."""
    c, w, K, tau = (np.asarray(x, float) for x in (c, w, K, tau))
    n = len(c)
    p = np.array(p_start, float) if p_start is not None else c / tau * sigma / (sigma - 1)
    converged = False
    for it in range(1, max_iter + 1):
        p_old = p.copy()
        for i in range(n):
            def g(pi):
                pp = p.copy(); pp[i] = pi
                s, q = shares_quantities(pp, w, E, A0, sigma)
                eps = sigma - (sigma - 1) * s[i]
                return tau[i] * pi * (1 - 1 / eps) - c[i] * (1 + kappa * (q[i] / K[i]) ** rho)
            lo, hi = c[i] / tau[i], 50 * c[i] / tau[i]
            p[i] = brentq(g, lo, hi, xtol=1e-14, rtol=1e-13)
        if np.max(np.abs(p - p_old) / p_old) < tol:
            converged = True
            break
    s, q = shares_quantities(p, w, E, A0, sigma)
    vc = np.array([var_cost(q[i], c[i], K[i], kappa, rho) for i in range(n)])
    return {"prices": p, "quantities": q, "shares": s, "variable_cost": vc, "utilisation": q / K,
            "converged": converged, "iterations": it}


def _kr(theta, opt):
    return opt["kappa"], float(theta.get("rho", opt["rho"]))


def setup_market(theta, opt, tau_v0, s_v):
    """Firm 0 = Vireon (wedge tau_v0 at base), 1..n = rivals (tau 1). Returns base arrays such that the
    base Nash has the target shares and every firm at the target utilisation (exact FOC, E = 1)."""
    sig, u = theta["sigma"], theta["utilisation"]
    kap, rho = _kr(theta, opt)
    nr = opt["n_rivals"]
    c = np.array([1.0] + [theta["rival_cost_ratio"] / tau_v0] * nr)
    tau = np.array([tau_v0] + [1.0] * nr)
    s = np.array([s_v] + [opt["rival_share"]] * nr)
    p = np.array([_foc_price(tau[i], c[i], s[i], u, sig, kap, rho) for i in range(nr + 1)])
    w = s * p ** (sig - 1)                 # denominator normalised to 1
    A0 = 1.0 - s.sum()
    q = s / p
    return {"c": c, "tau": tau, "w": w, "A0": A0, "K": q / u, "p": p, "q": q}


def eu_margin(theta, opt):
    """Symmetric EU market, no shocks: margin from the FOC (same as market.calibrate_symmetric)."""
    sig, u = theta["sigma"], theta["utilisation"]
    kap, rho = _kr(theta, opt)
    eps = sig - (sig - 1) * opt["eu_share"]
    p = (1 + kap * u ** rho) * eps / (eps - 1)
    return 1 - (1 + kap / (rho + 1) * u ** rho) / p


def _lagged(x, lag):
    x = np.asarray(x, float)
    return np.concatenate([np.repeat(x[:1], lag), x[:-lag]]) if lag > 0 else x


def _replay_line(theta, opt, ds, duty, cap_mult, s_v):
    """Monthly Nash path for one US product line. Returns arrays over months."""
    n = len(duty)
    lag = opt["price_lag_months"]
    d_price = _lagged(duty, lag)
    tau0 = 1 - opt["commission"] - duty[0]
    base = setup_market(theta, opt, tau0, s_v)
    kap, rho = _kr(theta, opt)
    fx = np.asarray(ds["fx"], float)
    fx_term = (fx[0] / fx) ** opt["fx_exposure"] if opt["fx_exposure"] else np.ones(n)
    riv_price = np.asarray(ds["rival_idx"], float)

    def solve(d, cm, capm, p0):
        c = base["c"].copy(); c[1:] *= cm
        tau = base["tau"].copy(); tau[0] = 1 - opt["commission"] - d
        K = base["K"].copy(); K[0] *= capm
        return solve_wedge(c, base["w"], K, 1.0, base["A0"], tau, theta["sigma"], kap, rho, p_start=p0)

    # Rivals' observed list-price index is an exogenous path: back out the rival cost shift that
    # makes the rivals' Nash price move by exactly that index (rivals also pass costs through < 1).
    inv = {}
    for v in sorted(set(np.round(riv_price, 10))):
        if abs(v - 1.0) < 1e-12:
            inv[v] = 1.0
            continue
        target = v * base["p"][1]
        inv[v] = brentq(lambda cm: solve(duty[0], cm, 1.0, base["p"])["prices"][1] - target, 0.5 * v, 2.0 * v,
                        xtol=1e-12)
    riv = np.array([inv[round(x, 10)] for x in riv_price]) * fx_term
    out = {k: np.full(n, np.nan) for k in ("p", "p_rival", "q", "avc", "u")}
    cache, p_prev = {}, base["p"]
    for t in range(n):
        key = (round(d_price[t], 10), round(riv[t], 10), round(cap_mult[t], 10))
        if key not in cache:
            cache[key] = solve(d_price[t], riv[t], cap_mult[t], p_prev)
        r = cache[key]
        p_prev = r["prices"]
        out["p"][t] = r["prices"][0]
        out["p_rival"][t] = float(np.mean(r["prices"][1:]))
        out["q"][t] = r["quantities"][0]
        out["avc"][t] = r["variable_cost"][0] / r["quantities"][0]
        out["u"][t] = r["utilisation"][0]
    tau_now = 1 - opt["commission"] - np.asarray(duty, float)
    out["margin"] = 1 - (out["avc"] + duty * out["p"]) / ((1 - opt["commission"]) * out["p"])
    out["price_idx"] = out["p"] / base["p"][0]
    out["rel_price"] = out["p"] / out["p_rival"]
    out["rel_price_base"] = base["p"][0] / base["p"][1]
    # margin if Vireon had kept its base list price (what "hold prices" gives at base volume)
    avc0 = base["c"][0] * (1 + kap / (rho + 1) * theta["utilisation"] ** rho)
    out["margin_hold"] = 1 - (avc0 + duty * base["p"][0]) / ((1 - opt["commission"]) * base["p"][0])
    out["tau_now"] = tau_now
    return out


def replay(theta, ds, opt=None, separators=True):
    """Run the price layer month by month with strategy off. Returns model series aligned with ds."""
    opt = {**DEFAULTS, **(opt or {})}
    theta = {k: float(v) for k, v in theta.items()}
    n = len(ds["months"])
    us = _replay_line(theta, opt, ds, np.asarray(ds["duty_pump"], float), np.ones(n), ds["vireon_us_share"])
    out = {"us_margin": us["margin"], "surcharge": us["price_idx"] - 1, "rel_price": us["rel_price"],
           "us_utilisation": us["u"], "eu_margin": np.full(n, eu_margin(theta, opt))}

    # customer base and service renewals: churn rises with the price gap to local rivals
    gap = np.maximum(0.0, np.log(us["rel_price"] / us["rel_price_base"]))
    churn_yr = np.clip(theta["churn_base_yr"] + theta["churn_price_slope"] * gap, 0.0, 0.95)
    out["churn_yr"] = churn_yr
    out["renewals"] = [1 - float(np.mean(churn_yr[max(0, r["end"] - 2): r["end"] + 1])) for r in ds["renewals"]]
    inflow = 1 - (1 - theta["churn_base_yr"]) ** (1 / 12)
    B = np.ones(n)
    for t in range(1, n):
        B[t] = B[t - 1] * (1 - churn_yr[t - 1]) ** (1 / 12) + inflow
    growth = (1 + ds["growth_us_yr"]) ** (np.arange(n) / 12)
    vol = us["q"] / us["q"][0] * B ** opt["access_elasticity"] * growth
    out["us_volume_idx"] = vol
    out["customer_base"] = B

    if separators:
        months = ds["months"]
        hours = np.asarray(ds["brno_us_hours"], float)
        cap = np.array([min(1.0, hours[t] / opt["brno_full_hours"]) if months[t] >= opt["brno_from_month"]
                        and hours[t] > 0 else 1.0 for t in range(n)])
        sep = _replay_line(theta, opt, ds, np.asarray(ds["duty_sep"], float), cap, ds["vireon_us_share"])
        out["sep_nash_surcharge"] = sep["price_idx"] - 1
        out["sep_nash_margin"] = sep["margin"]
        out["sep_hold_margin"] = sep["margin_hold"]
        out["sep_capacity_mult"] = cap
        out["sep_utilisation"] = sep["u"]
    return out
