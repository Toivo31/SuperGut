"""Price layer, no LLM: Bertrand-Nash with CES demand and an outside option.

Per market m and firm i:
  weight     w_i = appeal_i * access_i
  share      s_i = w_i p_i^(1-sigma) / (A0 + sum_j w_j p_j^(1-sigma))
  quantity   q_i = s_i * E / p_i                   (E = market expenditure per month)
  unit cost  c_i = mc_i * input_cost_index * (1 + tariff_i) * fx^fx_exposure_i
  var. cost  VC_i(q) = c_i q (1 + kappa/(rho+1) (q/K_i)^rho)  ->  marginal cost c_i (1 + kappa u^rho)
  profit     pi_i = p_i q_i - VC_i(q_i)
Nash prices are found by iterating damped best responses; each best response is a
bounded 1-D maximisation (scipy.optimize.minimize_scalar).
"""
import math

import numpy as np
from scipy.optimize import minimize_scalar


def var_cost(q, c, K, kappa, rho):
    u = q / K if K > 0 else 1e6
    return c * q * (1.0 + kappa / (rho + 1.0) * u ** rho)


def shares_quantities(p, w, E, A0, sigma):
    p = np.asarray(p, float)
    num = w * p ** (1.0 - sigma)
    den = A0 + num.sum()
    s = num / den
    q = s * E / p
    return s, q


def _profit_i(i, pi, p, w, c, K, E, A0, sigma, kappa, rho):
    pp = p.copy()
    pp[i] = pi
    _, q = shares_quantities(pp, w, E, A0, sigma)
    return pi * q[i] - var_cost(q[i], c[i], K[i], kappa, rho)


def solve_market(inputs, sigma, kappa, rho, damping=0.6, tol=1e-9, max_iter=300,
                 upper_mult=20.0, p_start=None):
    """inputs: dict with arrays c (unit cost), w (weights), K (capacity), scalars E, A0.
    Returns dict of prices, quantities, shares, revenue, variable cost, gross profit."""
    c, w, K = (np.asarray(inputs[k], float) for k in ("c", "w", "K"))
    E, A0 = float(inputs["E"]), float(inputs["A0"])
    n = len(c)
    # start from the no-capacity CES markup at small share
    p = np.array(p_start, float) if p_start is not None else c * sigma / (sigma - 1.0)
    converged, it, max_rel = False, 0, float("nan")
    for it in range(1, max_iter + 1):
        p_old = p.copy()
        for i in range(n):
            if w[i] <= 0:
                p[i] = c[i] * sigma / (sigma - 1.0)   # no access: price irrelevant
                continue
            f = lambda lp: -_profit_i(i, math.exp(lp), p, w, c, K, E, A0, sigma, kappa, rho)
            r = minimize_scalar(f, bounds=(math.log(c[i] * 1.0001), math.log(c[i] * upper_mult)),
                                method="bounded", options={"xatol": 1e-12})
            p[i] = (1 - damping) * p[i] + damping * math.exp(r.x)
        max_rel = float(np.max(np.abs(p - p_old) / p_old))
        if max_rel < tol:
            converged = True
            break
    s, q = shares_quantities(p, w, E, A0, sigma)
    vc = np.array([var_cost(q[i], c[i], K[i], kappa, rho) for i in range(n)])
    rev = p * q
    return {
        "prices": p.tolist(), "quantities": q.tolist(), "shares": s.tolist(),
        "revenue": rev.tolist(), "variable_cost": vc.tolist(),
        "gross_profit": (rev - vc).tolist(),
        "utilisation": (q / K).tolist(),
        "outside_share": float(1 - s.sum()),
        "solver": {"converged": converged, "iterations": it, "max_rel_change": max_rel},
    }


def calibrate_symmetric(n, share, revenue, utilisation, sigma, kappa, rho, c0=1.0, weight=1.0, solver=None,
                        verify=True):
    """Find E, A0, K0 so that n identical firms at Nash each have `share` and `revenue` with output at
    `utilisation` of capacity. Uses the symmetric first-order condition
        p = mc(u) * eps / (eps - 1),  eps = sigma - (sigma - 1) s,  mc(u) = c0 (1 + kappa u^rho),
    then (optionally) verifies it with the numerical Nash solver."""
    eps = sigma - (sigma - 1.0) * share
    p = c0 * (1 + kappa * utilisation ** rho) * eps / (eps - 1.0)
    q = revenue / p
    K = q / utilisation
    E = revenue / share
    A0 = weight * p ** (1 - sigma) * (1.0 / share - n)
    margin = 1 - c0 * (1 + kappa / (rho + 1) * utilisation ** rho) / p
    out = {"E": E, "A0": A0, "K0": K, "p0": p, "q0": q, "gross_margin": margin}
    if verify:
        solver = solver or {}
        res = solve_market({"c": [c0] * n, "w": [weight] * n, "K": [K] * n, "E": E, "A0": A0},
                           sigma, kappa, rho, **{k: solver[k] for k in ("damping", "tol", "max_iter") if k in solver})
        out["check"] = {"nash_price": res["prices"][0], "nash_share": res["shares"][0],
                        "rel_error_price": abs(res["prices"][0] - p) / p, "solver": res["solver"]}
    return out
