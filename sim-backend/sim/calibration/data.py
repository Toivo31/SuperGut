"""Load the moments and exogenous paths the price layer is calibrated to.

All series are monthly, Dec 2024 - Nov 2026 (24 months). Index 0-11 = fit window
(Dec 2024 - Nov 2025), 12-23 = test window (Dec 2025 - Nov 2026). Missing values are NaN.
The raw Vireon CSVs are NOT in the repository; pass their folder (VIREON_DATA_DIR).
"""
import csv
import math
import os

import numpy as np

MONTHS = [f"{y}-{m:02d}" for y, m in [(2024, 12)] + [(2025, k) for k in range(1, 13)] + [(2026, k) for k in range(1, 12)]]
TRAIN = list(range(0, 12))
TEST = list(range(12, 24))
PUMPS = ("Dosing pumps", "Process pumps")

DEFAULT_DIRS = [os.environ.get("VIREON_DATA_DIR", ""), "/mnt/project-files/vireon-data",
                os.path.join(os.path.dirname(__file__), "..", "..", "..", "vireon-data")]


def find_data_dir(path=None):
    for d in ([path] if path else []) + DEFAULT_DIRS:
        if d and os.path.exists(os.path.join(d, "revenue_margin_monthly.csv")):
            return os.path.abspath(d)
    return None


def _rows(d, name):
    with open(os.path.join(d, name), newline="") as f:
        return list(csv.DictReader(f))


def _quarter_end(q):            # "2025-Q3" -> "2025-09"
    y, k = q.split("-Q")
    return f"{y}-{int(k) * 3:02d}"


def load_vireon(data_dir=None):
    d = find_data_dir(data_dir)
    if d is None:
        raise FileNotFoundError("Vireon data folder not found: pass --data-dir or set VIREON_DATA_DIR")
    ix = {m: i for i, m in enumerate(MONTHS)}
    n = len(MONTHS)
    nan = lambda: np.full(n, np.nan)
    ds = {k: nan() for k in ("duty_pump", "duty_sep", "surcharge", "us_margin", "us_units", "sep_margin",
                             "sep_units", "eu_margin", "rel_price", "rival_idx", "fx", "brno_us_hours")}

    # US equipment: duty, surcharge, margin and units by product line
    acc = {}
    for r in _rows(d, "us_equipment_margin_monthly.csv"):
        i = ix.get(r["month"])
        if i is None:
            continue
        a = acc.setdefault((i, r["product_line"] in PUMPS), [0.0, 0.0, 0.0])
        a[0] += float(r["net_revenue_eur"]); a[1] += float(r["margin_eur"]); a[2] += float(r["units_shipped"])
        if r["product_line"] == "Dosing pumps":
            ds["duty_pump"][i] = float(r["us_duty_rate_pct"]) / 100
            ds["surcharge"][i] = float(r["surcharge_pct"]) / 100
        if r["product_line"] == "Separators":
            ds["duty_sep"][i] = float(r["us_duty_rate_pct"]) / 100
    for (i, pump), (rev, mar, units) in acc.items():
        key = "us" if pump else "sep"
        ds[f"{key}_units"][i] = units
        if rev > 0:
            ds[f"{key}_margin"][i] = mar / rev
    # tariff schedule for separators where no shipment row carries the rate (e.g. Nov 2026: zero units)
    for i, m in enumerate(MONTHS):
        if math.isnan(ds["duty_sep"][i]):
            ds["duty_sep"][i] = 0.15 if m >= "2026-11" else 0.05 if m >= "2026-08" else 0.02

    # Non-US equipment margin (Nordics, Rest of Europe, SEA; SEA tariffs 0-5% ignored)
    eu = {}
    for r in _rows(d, "revenue_margin_monthly.csv"):
        i = ix.get(r["month"])
        if i is None or r["market"] == "United States" or r["product_line"] == "Lifecycle service":
            continue
        a = eu.setdefault(i, [0.0, 0.0]); a[0] += float(r["net_revenue_eur"]); a[1] += float(r["gross_margin_eur"])
    for i, (rev, gm) in eu.items():
        ds["eu_margin"][i] = gm / rev

    # US dosing pumps: price vs local rivals and the rivals' own list-price index
    for r in _rows(d, "price_position_monthly.csv"):
        i = ix.get(r["month"])
        if i is not None and r["market"] == "United States" and r["product_line"] == "Dosing pumps":
            ds["rel_price"][i] = float(r["price_vs_local_competitors"]) / 100
            ds["rival_idx"][i] = float(r["local_competitor_price_index"]) / 100

    # FX: ECB month-end USD per EUR (real data)
    for r in _rows(d, "fx_usd_eur_ecb.csv"):
        i = ix.get(r["TIME_PERIOD"][:7])
        if i is not None:
            ds["fx"][i] = float(r["OBS_VALUE"])

    # Brno: mean weekly assembly hours on US separator orders (0 before the Sep 2026 move)
    hrs = {}
    for r in _rows(d, "brno_assembly_hours_weekly.csv"):
        i = ix.get(r["week_start"][:7])
        if i is not None:
            hrs.setdefault(i, []).append(float(r["assembly_hours_us_orders"]))
    for i, v in hrs.items():
        ds["brno_us_hours"][i] = float(np.mean(v))

    # Service renewals by quarter (complete quarters only), mapped to the quarter's last month
    ren = []
    for r in _rows(d, "us_service_renewals_quarterly.csv"):
        if r["status"] != "complete":
            continue
        end = _quarter_end(r["quarter"])
        if end in ix:
            ren.append({"quarter": r["quarter"], "end": ix[end], "rate": float(r["renewal_rate_pct"]) / 100,
                        "n": int(r["contracts_due"])})
    ds["renewals"] = ren

    # Market growth (directly measured, not fitted)
    g = {r["region"]: float(r["market_growth_pct"]) for r in _rows(d, "dosing_pump_market_annual.csv")
         if r["year"] == "2025"}
    sh = {r["region"]: float(r["vireon_share_pct"]) for r in _rows(d, "dosing_pump_market_annual.csv")
          if r["year"] == "2024"}
    ds["growth_us_yr"] = g["United States"] / 100
    ds["growth_eu_yr"] = g["Europe"] / 100
    ds["vireon_us_share"] = sh["United States"] / 100
    ds["months"] = list(MONTHS)
    ds["source"] = d
    return ds


def synthetic_dataset():
    """Exogenous paths shaped like the case (no moments). Used by tests and the parameter-recovery check."""
    n = len(MONTHS)
    duty = np.array([0.017] * 5 + [0.117] * 4 + [0.15] * 15)
    surch = np.zeros(n)
    ds = {
        "duty_pump": duty, "duty_sep": np.array([0.02] * 20 + [0.05] * 3 + [0.15]),
        "rival_idx": np.array([1.0] * 7 + [1.015] * 8 + [1.035] * 9),
        "fx": np.linspace(1.04, 1.16, n), "brno_us_hours": np.array([0.0] * 21 + [450, 420, 370]),
        "surcharge": surch, "renewals": [{"quarter": f"q{k}", "end": e, "rate": np.nan, "n": 18}
                                         for k, e in enumerate([0, 3, 6, 9, 12, 15, 18, 21])],
        "growth_us_yr": 0.054, "growth_eu_yr": 0.028, "vireon_us_share": 0.02,
        "months": list(MONTHS), "source": "synthetic",
    }
    for k in ("us_margin", "us_units", "sep_margin", "sep_units", "eu_margin", "rel_price"):
        ds[k] = np.full(n, np.nan)
    return ds
