"""Automated run report: one self-contained HTML page from a run's export folder.

  python tools/report_run.py runs/<run_id>            # writes runs/<run_id>/export/report.html
  python tools/report_run.py runs/<run_id> --out x.html

Reads only the export files (docs/output-protocol.md), so it works for any run, old or new, DM on or off.
Layout, one reading column, most important first:
  1. Who leads: one sentence, a standings table, at most 3 findings written by rules from the data
  2. One main chart (cumulative discounted profit) and three small ones (share, price, cash)
  3. Key moments: the 3 months whose drawn scenario moved the firms most
  4. Did the moves come through? (DM runs): code odds against what happened, as two stacked bars
  5. Health: one line when clean, otherwise only the problems
  6. Details, collapsed: final state per firm, every month, all health checks
No network, no libraries: inline SVG plus a few lines of JS for hover tooltips.
"""
import argparse
import html
import json
import os
import sys

FIRM_COLORS = [("#257de0", "#338ced"), ("#f47230", "#e76624"), ("#00b894", "#00a888"),
               ("#f2a600", "#d28e05"), ("#ee7fac", "#e24d8b"), ("#008a17", "#0aac23")]
TAG_LABEL = {"success": "Delivered", "success_with_cost": "Delivered, over budget", "partial": "Partly delivered",
             "failure": "Not delivered", None: "No roll"}
TAG_CLASS = {"success": "good", "success_with_cost": "warn", "partial": "serious", "failure": "crit", None: "muted"}


def esc(x):
    return html.escape("" if x is None else str(x))


def load(exp, name, default=None):
    p = os.path.join(exp, name)
    if not os.path.exists(p):
        return default
    with open(p) as fh:
        return json.load(fh)


def fmt(v, d=1, unit=""):
    if v is None:
        return "–"
    s = f"{v:,.{d}f}".replace("-", "−")
    return s + unit


def signed(v, d=1, unit=""):
    if v is None:
        return "–"
    return ("+" if v >= 0 else "−") + f"{abs(v):,.{d}f}" + unit


def short(text, n=110):
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[: n - 1].rsplit(" ", 1)[0] + "…"


# ------------------------------------------------------------------ data shaping
def series(ts, firms, col, market=None):
    """{firm: [(round, value), ...]} taking one row per firm and round (firm totals repeat per market)."""
    out = {f: {} for f in firms}
    for r in ts:
        if market and r["market_id"] != market:
            continue
        if r["firm_id"] in out and r["round"] not in out[r["firm_id"]]:
            out[r["firm_id"]][r["round"]] = r.get(col)
    return {f: sorted(v.items()) for f, v in out.items()}


def findings(man, ts, rounds, decisions, firms, npv, share, price, cash):
    """Rule-based headline findings, most important first. Each item: (kind, html)."""
    out = []
    last = max((t for f in firms for t, _ in npv[f]), default=0)
    fin = {f: dict(npv[f]).get(last) for f in firms}
    rank = sorted(firms, key=lambda f: -(fin[f] if fin[f] is not None else -1e18))
    if len(rank) >= 2 and fin[rank[0]] is not None:
        gap = fin[rank[0]] - fin[rank[1]]
        out.append(("lead", f"<b>{esc(rank[0])} leads</b> on discounted profit after {last} months: "
                            f"{fmt(fin[rank[0]])} M EUR, {fmt(gap)} M ahead of {esc(rank[1])}."))
    # leader changes
    leaders = []
    for t in sorted({t for f in firms for t, _ in npv[f]}):
        vals = {f: dict(npv[f]).get(t) for f in firms}
        if all(v is not None for v in vals.values()):
            leaders.append((t, max(vals, key=vals.get)))
    changes = [(t, f) for (t, f), (_, g) in zip(leaders[1:], leaders[:-1]) if f != g]
    if changes:
        out.append(("info", f"The lead changed hands {len(changes)} time{'s' if len(changes) > 1 else ''}"
                            f" (last in month {changes[-1][0]}, to {esc(changes[-1][1])})."))
    elif leaders:
        out.append(("info", f"{esc(leaders[-1][1])} led from month {leaders[0][0]} and never lost the lead."))
    # negative NPV / cash
    neg = [f for f in firms if fin[f] is not None and fin[f] < 0]
    if neg:
        out.append(("warn", f"{', '.join(map(esc, neg))} {'is' if len(neg) == 1 else 'are'} below zero on cumulative "
                            f"discounted profit: move spending has outrun what it earned so far."))
    lowcash = [f for f in firms if cash[f] and cash[f][-1][1] is not None and cash[f][0][1] is not None
               and cash[f][-1][1] < 0.25 * cash[f][0][1]]
    if lowcash:
        out.append(("warn", f"Cash ran low for {', '.join(map(esc, lowcash))}: under a quarter of the starting cash."))
    # share and price movement
    if share and all(share[f] for f in firms):
        mv = {f: share[f][-1][1] - share[f][0][1] for f in firms}
        top = max(mv, key=lambda f: abs(mv[f]))
        if abs(mv[top]) >= 0.002:
            out.append(("info", f"Biggest share shift: {esc(top)} {signed(100 * mv[top], 1, ' pts')} "
                                f"({fmt(100 * share[top][0][1], 1)}% → {fmt(100 * share[top][-1][1], 1)}%)."))
    if price and all(price[f] for f in firms):
        p0 = sum(price[f][0][1] for f in firms) / len(firms)
        p1 = sum(price[f][-1][1] for f in firms) / len(firms)
        out.append(("info", f"Average price moved {signed(100 * (p1 / p0 - 1), 1, '%')} over the run "
                            f"({fmt(p0, 3)} → {fmt(p1, 3)}, index with start unit cost = 1)."))
    # DM delivery vs odds
    rolls = [d for f in firms for d in decisions.get(f, []) if d.get("dm_outcome")]
    if rolls:
        got = sum(d["dm_outcome"] in ("success", "success_with_cost") for d in rolls) / len(rolls)
        exp = sum((d.get("dm_odds_success") or 0) + (d.get("dm_odds_success_with_cost") or 0) for d in rolls) / len(rolls)
        kind = "warn" if abs(got - exp) > 0.10 else "info"
        out.append((kind, f"Moves delivered {fmt(100 * got, 0)}% of the time; the code odds said {fmt(100 * exp, 0)}%"
                          f" ({len(rolls)} funded moves){'. Outcomes run hotter than the odds.' if got - exp > 0.10 else '.'}"))
    return out


# ------------------------------------------------------------------ SVG charts

# ------------------------------------------------------------------ SVG charts
def line_chart(title, data, firms, yfmt, unit, zero_line=False, w=760, h=260, ticks_n=4, labels=True):
    pts = [(t, v) for f in firms for t, v in data[f] if v is not None]
    if not pts:
        return ""
    xs = sorted({t for t, _ in pts})
    lo, hi = min(v for _, v in pts), max(v for _, v in pts)
    if zero_line:
        lo, hi = min(lo, 0), max(hi, 0)
    if hi - lo < 1e-9:
        lo, hi = lo - 1, hi + 1
    pad = (hi - lo) * 0.06
    lo, hi = lo - pad, hi + pad
    L, R, T, B = 44, (34 if labels else 10), 8, 22
    X = lambda t: L + (w - L - R) * ((t - xs[0]) / max(1, xs[-1] - xs[0]))   # noqa: E731
    Y = lambda v: T + (h - T - B) * (1 - (v - lo) / (hi - lo))               # noqa: E731
    g = []
    for v in _nice_ticks(lo, hi, ticks_n):
        cls = "axis" if zero_line and abs(v) < 1e-9 else "grid"
        g.append(f'<line class="{cls}" x1="{L}" x2="{w - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}"/>'
                 f'<text class="tick" x="{L - 6}" y="{Y(v) + 4:.1f}" text-anchor="end">{esc(yfmt(v))}</text>')
    step = max(1, round(len(xs) / 5))
    for t in xs[::step]:
        g.append(f'<text class="tick" x="{X(t):.1f}" y="{h - 5}" text-anchor="middle">{t}</text>')
    lines, ends = [], []
    for i, f in enumerate(firms):
        d = [(t, v) for t, v in data[f] if v is not None]
        if not d:
            continue
        path = " ".join(f"{'M' if j == 0 else 'L'}{X(t):.1f},{Y(v):.1f}" for j, (t, v) in enumerate(d))
        lines.append(f'<path class="ln s{i}" d="{path}"/>')
        ends.append([Y(d[-1][1]), f, i])
    if labels:   # direct labels at line ends, spread so they never overlap
        ends.sort()
        for k in range(1, len(ends)):
            ends[k][0] = max(ends[k][0], ends[k - 1][0] + 13)
        for y, f, i in ends:
            lines.append(f'<text class="end s{i}" x="{w - R + 6}" y="{y + 4:.1f}">{esc(f)}</text>')
    xw = (w - L - R) / max(1, len(xs) - 1)
    tips = []
    for t in xs:
        rows = "".join(f"<div><i class='sw s{i}'></i>{esc(f)}<b>{esc(yfmt(dict(data[f]).get(t)))}{esc(unit)}</b></div>"
                       for i, f in enumerate(firms) if dict(data[f]).get(t) is not None)
        tips.append(f'<rect class="hit" x="{X(t) - xw / 2:.1f}" y="{T}" width="{xw:.1f}" height="{h - T - B}" '
                    f'data-x="{X(t):.1f}" data-tip="{esc(f"<div class=tt-h>Month {t}</div>" + rows)}"/>')
    return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">{"".join(g)}'
            f'<line class="xhair" x1="0" x2="0" y1="{T}" y2="{h - B}"/>{"".join(lines)}{"".join(tips)}</svg>')


def _nice_ticks(lo, hi, n):
    import math
    raw = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(raw))
    step = min((m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw), default=mag * 10)
    out, v = [], math.ceil(lo / step) * step
    while v <= hi + 1e-12:
        out.append(round(v, 10))
        v += step
    return out


def stacked(label, parts):
    segs = "".join(f'<span class="seg {TAG_CLASS[k]}" style="flex:{max(v, 0.0001):.4f}" title="{esc(TAG_LABEL[k])} {100 * v:.0f}%">'
                   f'{f"{100 * v:.0f}%" if v >= 0.08 else ""}</span>' for k, v in parts)
    return f'<div class="stk"><span class="stk-l">{esc(label)}</span><span class="stk-bar">{segs}</span></div>'


# ------------------------------------------------------------------ page
def build(run_dir):
    exp = os.path.join(run_dir, "export") if os.path.isdir(os.path.join(run_dir, "export")) else run_dir
    man = load(exp, "manifest.json") or sys.exit(f"no manifest.json in {exp}")
    ts = load(exp, "timeseries.json", [])
    rounds = load(exp, "rounds.json", [])
    scen = load(exp, "scenarios.json", [])
    decisions = load(exp, "decisions.json", {})
    markets = load(exp, "markets.json", [])
    firms = man["firms"]
    m0 = man["markets"][0]
    npv = series(ts, firms, "npv_cumulative")
    share = series(ts, firms, "share", m0)
    price = series(ts, firms, "price", m0)
    cash = series(ts, firms, "stock_cash")
    profit = series(ts, firms, "profit_total")
    last = max((t for f in firms for t, _ in npv[f]), default=0)
    fin = {f: dict(npv[f]).get(last) for f in firms}
    rank = sorted(firms, key=lambda f: -(fin[f] if fin[f] is not None else -1e18))
    dm_on = any(d.get("dm_level") for f in firms for d in decisions.get(f, []))
    scen_by_round = {s["round"]: s for s in scen}
    dec_by = {f: {d["round"]: d for d in decisions.get(f, [])} for f in firms}
    cost = man.get("llm_cost_usd") or 0
    nR = max(1, len(rounds))

    # ---- 1. summary: standings table + at most 4 findings
    rows = ""
    for pos, f in enumerate(rank, 1):
        i = firms.index(f)
        s_last = share[f][-1][1] if share[f] else None
        c_last = cash[f][-1][1] if cash[f] else None
        rows += (f'<tr><td class="pos">{pos}</td><td><i class="sw s{i}"></i>{esc(f)}</td>'
                 f'<td class="num big">{fmt(fin[f])}</td><td class="num">{fmt(100 * s_last, 1) if s_last is not None else "–"}%</td>'
                 f'<td class="num">{fmt(c_last, 0)}</td></tr>')
    find = findings(man, ts, rounds, decisions, firms, npv, share, price, cash)
    lead_f = next((h for k, h in find if k == "lead"), "")
    find = [x for x in find if x[0] == "warn" and "Moves delivered" not in x[1]][:2] + \
        [x for x in find if x[0] == "info" and "Moves delivered" not in x[1]]
    find = find[:3]
    find_html = "".join(f'<li class="{k}">{t}</li>' for k, t in find)

    # ---- 2. charts: one main, three small
    main_chart = line_chart("Cumulative discounted profit", npv, firms, lambda v: fmt(v, 0), " M", zero_line=True)
    small = [("Market share", "%", line_chart("Market share", share, firms, lambda v: fmt(100 * v, 1) if v is not None else "–", "%",
                                               w=360, h=180, ticks_n=3, labels=False)),
             ("Price index", "start unit cost = 1", line_chart("Price", price, firms, lambda v: fmt(v, 2), "", w=360, h=180, ticks_n=3, labels=False)),
             ("Cash", "EUR M", line_chart("Cash", cash, firms, lambda v: fmt(v, 0), " M", zero_line=True, w=360, h=180, ticks_n=3, labels=False))]
    small_html = "".join(f'<figure><figcaption>{esc(a)} <span>{esc(b)}</span></figcaption>{c}</figure>' for a, b, c in small)
    legend = "".join(f'<span><i class="sw s{i}"></i>{esc(f)}</span>' for i, f in enumerate(firms))

    # ---- 3. key moments: the 3 months whose drawn scenario moved firms most
    def swing(t):
        best = 0.0
        for f in firms:
            p = dict(profit[f])
            if t in p and t + 1 in p and p[t] is not None and p[t + 1] is not None:
                best = max(best, abs(p[t + 1] - p[t]))
            sc = scen_by_round.get(t, {})
            ch = next((s for s in sc.get("scenarios", []) if s.get("scenario_id") == sc.get("chosen_scenario")), None)
            ip = ((ch or {}).get("impact_preview") or {}).get(f) or {}
            best = max(best, abs(ip.get("delta_npv_horizon") or 0) / 36.0)
        return best
    picks = sorted(sorted((r["round"] for r in rounds), key=swing, reverse=True)[:3])
    moments = []
    for t in picks:
        r = next(x for x in rounds if x["round"] == t)
        prob = (r.get("probabilities") or {}).get(r.get("chosen_scenario"))
        n_opt = len(r.get("scenario_ids") or [])
        mv = "".join(f'<li><i class="sw s{firms.index(f)}"></i><b>{esc(f)}</b> {esc(short(dec_by[f].get(t, {}).get("move") or (r.get("moves") or {}).get(f), 140))}'
                     + (f' <span class="out {TAG_CLASS[dec_by[f].get(t, {}).get("dm_outcome")]}">{esc(TAG_LABEL[dec_by[f].get(t, {}).get("dm_outcome")])}</span>'
                        if dm_on and not dec_by[f].get(t, {}).get("no_roll") else "") + "</li>" for f in firms)
        moments.append(f'<li class="moment"><div class="m-when">Month {t}</div><div class="m-body">'
                       f'<h3>{esc(r.get("chosen_title"))}</h3>'
                       f'<p class="m-meta">Drawn from {n_opt} options · {fmt(100 * prob, 0) if prob is not None else "–"}% likely</p>'
                       f'<p>{esc(short(r.get("chosen_narrative"), 240))}</p>'
                       f'<details><summary>The three moves</summary><ul class="mv">{mv}</ul></details></div></li>')

    # ---- 4. moves vs odds (DM runs)
    dm_html = ""
    if dm_on:
        rolls = [d for f in firms for d in decisions.get(f, []) if d.get("dm_outcome")]
        if rolls:
            n = len(rolls)
            keys = ["success", "success_with_cost", "partial", "failure"]
            got = [(k, sum(d["dm_outcome"] == k for d in rolls) / n) for k in keys]
            exp_ = [(k, sum(d.get(f"dm_odds_{k}") or 0 for d in rolls) / n) for k in keys]
            g_ok, e_ok = got[0][1] + got[1][1], exp_[0][1] + exp_[1][1]
            cov = sum(d.get("dm_coverage") or 0 for d in rolls) / n
            verdict = ("Outcomes matched the odds." if abs(g_ok - e_ok) <= 0.10 else
                       f"Moves came through more often than the odds allow: {fmt(100 * g_ok, 0)}% delivered against {fmt(100 * e_ok, 0)}% expected."
                       if g_ok > e_ok else
                       f"Moves came through less often than the odds: {fmt(100 * g_ok, 0)}% delivered against {fmt(100 * e_ok, 0)}% expected.")
            keyrow = "".join(f'<span><i class="dot {TAG_CLASS[k]}"></i>{esc(TAG_LABEL[k])}</span>' for k in keys)
            dm_html = (f'<section><h2>Did the moves come through?</h2>'
                       f'<p>{esc(verdict)} Firms funded on average {fmt(100 * cov, 0)}% of what their aims cost at list price, '
                       f'which is why the odds are low. Based on {n} funded moves.</p>'
                       f'{stacked("Code odds", exp_)}{stacked("What happened", got)}<p class="key">{keyrow}</p></section>')

    # ---- 5. health: one line when clean, otherwise only the problems
    fb = sum(r.get("llm_fallbacks") or 0 for r in rounds)
    calls = sum(r.get("llm_calls") or 0 for r in rounds)
    checks = [
        ("LLM calls fell back to a default", fb, calls, fb / max(1, calls) < 0.05),
        ("Months used a code template scenario", sum(any(s.get("source") == "template" for s in sc.get("scenarios", [])) for sc in scen), nR, None),
        ("Months had a probability warning", sum(bool(r.get("probability_warning")) for r in rounds), nR, None),
        ("Months where the decision model fell back", sum(bool(r.get("decision_model_fallback_used")) for r in rounds), nR, None),
        ("Months where the price solver did not converge", sum(m.get("solver_converged") is False for m in markets), nR, None),
    ]
    issues = [(lbl, k, n) for lbl, k, n, _ in checks if k]
    cpr = cost / nR
    if cpr > 0.01:
        issues.append((f"LLM cost above USD 0.01 a month ({cpr:.4f})", 1, 1))
    if issues:
        health = ('<ul class="issues">' + "".join(f'<li><b>{k} of {n}</b> {esc(lbl.lower())}</li>' for lbl, k, n in issues) + "</ul>")
        health_head = f"{len(issues)} thing{'s' if len(issues) > 1 else ''} to look at"
    else:
        health, health_head = "", "All checks clean"
    health_all = "".join(f'<tr><td>{esc(lbl)}</td><td class="num">{k} of {n}</td></tr>' for lbl, k, n, _ in checks)

    # ---- 6. details (collapsed)
    def at(col, f, first=False):
        rows_ = [r for r in ts if r["firm_id"] == f]
        if not rows_:
            return None
        r = min(rows_, key=lambda r: r["round"]) if first else next((r for r in rows_ if r["round"] == last), None)
        return r.get(col) if r else None
    cols = [("Price", "price", 3, 1), ("Share %", "share", 2, 100), ("Profit / month", "profit_total", 2, 1),
            ("Cash", "stock_cash", 0, 1), ("Capacity", "stock_capacity", 1, 1), ("Utilisation %", "utilisation", 0, 100),
            ("Knowledge", "stock_knowledge", 0, 1), ("Customer base", "stock_customer_base", 0, 1)]
    fhead = "".join(f'<th class="num">{esc(c[0])}</th>' for c in cols)
    fbody = ""
    for f in firms:
        tds = ""
        for _, col, d, k in cols:
            v1, v0 = at(col, f), at(col, f, True)
            sub = "" if v1 is None or v0 is None else f'<small>from {fmt(v0 * k, d)}</small>'
            tds += f'<td class="num">{fmt(None if v1 is None else v1 * k, d)}{sub}</td>'
        fbody += f'<tr><td><i class="sw s{firms.index(f)}"></i>{esc(f)}</td>{tds}</tr>'
    tl = ""
    for r in rounds:
        t = r["round"]
        prob = (r.get("probabilities") or {}).get(r.get("chosen_scenario"))
        cells = "".join(f'<td>{esc(short(dec_by[f].get(t, {}).get("move") or (r.get("moves") or {}).get(f), 80))}'
                        + (f' <span class="out {TAG_CLASS[dec_by[f].get(t, {}).get("dm_outcome")]}">{esc(TAG_LABEL[dec_by[f].get(t, {}).get("dm_outcome")])}</span>'
                           if dm_on and not dec_by[f].get(t, {}).get("no_roll") else "") + "</td>" for f in firms)
        tl += (f'<tr><td class="num">{t}</td><td>{esc(r.get("chosen_title"))} <small>{fmt(100 * prob, 0) if prob is not None else "–"}%</small></td>{cells}</tr>')

    css_firms = "".join(f".s{i}{{--c:{lc}}}" for i, (lc, _) in enumerate(FIRM_COLORS[: len(firms)]))
    dark_firms = "".join(f".s{i}{{--c:{dc}}}" for i, (_, dc) in enumerate(FIRM_COLORS[: len(firms)]))
    status = "" if man.get("status") == "complete" else f" · in progress, {man.get('rounds_completed')} of {man.get('rounds_planned')}"
    lead_line = lead_f
    meta = (f"{man.get('rounds_completed')} months{status} · {len(firms)} firms · "
            f"{'DM on' if dm_on else 'legacy strategy layer'} · firms on {esc(man.get('llm_model') or 'mock')} · USD {cost:.3f}")
    return TEMPLATE.format(
        title=esc(f"Run {man['run_id']}"), run_id=esc(man["run_id"]), meta=meta, lead=lead_line,
        exported=esc(man.get("exported_at", "")[:16].replace("T", " ")), standings=rows, findings=find_html,
        main_chart=main_chart, small=small_html, legend=legend, moments="".join(moments), dm=dm_html,
        health_head=health_head, health=health, health_all=health_all, health_cls="ok" if not issues else "warn",
        fhead=fhead, fbody=fbody, th_firms="".join(f"<th>{esc(f)}</th>" for f in firms), timeline=tl,
        css_firms=css_firms, dark_firms=dark_firms)


TEMPLATE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{title}</title><meta name="claude:viewport-fit-sides" content="cover"><style>
/* one reading column; summary first, detail collapsed. Firm colours only on data marks; status colours only for outcomes. */
:root{{color-scheme:light;--bg:#f7f7f5;--paper:#ffffff;--ink:#1c1c1a;--ink2:#6b6b66;--line:#e6e5e0;--axis:#c4c3bd;
--good:#0aac23;--warn:#e0a000;--serious:#f18a59;--crit:#dc3c3d;--none:#c4c3bd}}
{css_firms}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{color-scheme:dark;--bg:#121211;--paper:#1b1b1a;--ink:#ecebe6;--ink2:#9d9c96;--line:#2e2e2c;--axis:#4a4a47;--none:#4a4a47}}
:root:not([data-theme="light"]) {dark_firms}}}
:root[data-theme="dark"]{{color-scheme:dark;--bg:#121211;--paper:#1b1b1a;--ink:#ecebe6;--ink2:#9d9c96;--line:#2e2e2c;--axis:#4a4a47;--none:#4a4a47}}
:root[data-theme="dark"] {dark_firms}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif;
padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}}
main{{max-width:820px;margin:0 auto;padding-block:40px 72px}}
h1{{font-size:24px;letter-spacing:-.01em;margin:0}}h2{{font-size:17px;margin:0 0 10px}}h3{{font-size:15px;margin:0}}
.meta{{color:var(--ink2);font-size:13px;margin:6px 0 0}}
section{{margin-top:44px}}p{{margin:0 0 10px}}
.lead{{font-size:18px;margin:28px 0 14px}}
table{{width:100%;border-collapse:collapse;font-size:14px}}th{{text-align:left;color:var(--ink2);font-weight:500;font-size:12px;padding:6px 10px;border-bottom:1px solid var(--axis)}}
td{{padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top}}td:first-child,th:first-child{{padding-left:0}}
.num{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}}.big{{font-weight:650}}.pos{{color:var(--ink2);width:24px}}
td small{{display:block;color:var(--ink2);font-size:11px}}
.sw{{display:inline-block;width:10px;height:10px;border-radius:3px;background:var(--c);margin-right:8px;vertical-align:-1px}}
.findings{{margin:18px 0 0;padding-left:18px;display:grid;gap:6px}}.findings li::marker{{color:var(--ink2)}}.findings li.warn::marker{{color:var(--crit)}}
.chart-head{{display:flex;justify-content:space-between;align-items:baseline;gap:12px;flex-wrap:wrap}}
.legend{{display:flex;gap:14px;font-size:13px;color:var(--ink2)}}
svg{{width:100%;height:auto;display:block;overflow:visible}}
.grid{{stroke:var(--line)}}.axis{{stroke:var(--axis)}}.tick{{fill:var(--ink2);font-size:11px;font-variant-numeric:tabular-nums}}
.ln{{fill:none;stroke:var(--c);stroke-width:2;stroke-linejoin:round;stroke-linecap:round}}.end{{fill:var(--c);font-size:12px;font-weight:650}}
.hit{{fill:transparent}}.xhair{{stroke:var(--axis);opacity:0}}
.small{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px;margin-top:22px}}
@media (max-width:640px){{.small{{grid-template-columns:1fr}}}}
figure{{margin:0;min-width:0}}figcaption{{font-size:13px;font-weight:600;margin-bottom:4px}}figcaption span{{color:var(--ink2);font-weight:400}}
#tt{{position:fixed;pointer-events:none;background:var(--paper);color:var(--ink);box-shadow:0 0 0 1px var(--line),0 6px 18px rgba(0,0,0,.12);border-radius:8px;padding:8px 10px;font-size:12px;display:none;z-index:9}}
#tt div{{display:flex;align-items:center;gap:6px}}#tt b{{margin-left:auto;padding-left:12px;font-variant-numeric:tabular-nums}}.tt-h{{font-weight:650}}#tt .sw{{width:8px;height:8px;margin:0}}
.moments{{list-style:none;margin:0;padding:0}}.moment{{display:grid;grid-template-columns:84px minmax(0,1fr);gap:16px;padding:16px 0;border-top:1px solid var(--line)}}
.m-when{{color:var(--ink2);font-size:13px;font-weight:600;padding-top:1px}}.m-meta{{color:var(--ink2);font-size:13px;margin:2px 0 8px}}
@media (max-width:520px){{.moment{{grid-template-columns:1fr;gap:4px}}}}
details summary{{cursor:pointer;color:var(--ink2);font-size:13px}}details summary:hover{{color:var(--ink)}}
.mv{{list-style:none;padding:0;margin:8px 0 0;display:grid;gap:6px;font-size:13px}}
.out{{display:inline-block;font-size:11px;font-weight:600;white-space:nowrap;color:var(--ink2)}}.out::before{{content:"";display:inline-block;width:7px;height:7px;border-radius:50%;margin:0 4px 1px 2px;background:var(--none)}}
.out.good::before,.dot.good,.seg.good{{background:var(--good)}}.out.warn::before,.dot.warn,.seg.warn{{background:var(--warn)}}
.out.serious::before,.dot.serious,.seg.serious{{background:var(--serious)}}.out.crit::before,.dot.crit,.seg.crit{{background:var(--crit)}}
.stk{{display:grid;grid-template-columns:110px minmax(0,1fr);align-items:center;gap:12px;margin:10px 0}}.stk-l{{font-size:13px;color:var(--ink2)}}
.stk-bar{{display:flex;gap:2px;height:22px}}.seg{{display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:600;color:#fff;min-width:2px}}
.seg:first-child{{border-radius:4px 0 0 4px}}.seg:last-child{{border-radius:0 4px 4px 0}}.seg.warn,.seg.serious{{color:#1c1c1a}}
.key{{display:flex;gap:14px;flex-wrap:wrap;font-size:12px;color:var(--ink2);margin-top:6px}}.dot{{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:5px}}
.health{{display:flex;align-items:center;gap:8px;font-weight:600}}.health::before{{content:"";width:10px;height:10px;border-radius:50%;background:var(--good)}}.health.warn::before{{background:var(--warn)}}
.issues{{margin:8px 0 0;padding-left:18px;font-size:14px}}
.detail{{border-top:1px solid var(--line);padding:14px 0}}.detail > summary{{font-size:15px;font-weight:600;color:var(--ink)}}
.scroll{{overflow-x:auto;margin-top:10px}}.tl td{{min-width:150px;font-size:13px}}.tl td:first-child,.tl td:nth-child(2){{min-width:0}}
footer{{margin-top:40px;color:var(--ink2);font-size:12px}}
</style></head><body><main>
<header><h1>Run {run_id}</h1><p class="meta">{meta}</p></header>

<p class="lead">{lead}</p>
<table><thead><tr><th></th><th>Firm</th><th class="num">Discounted profit, EUR M</th><th class="num">Share</th><th class="num">Cash, EUR M</th></tr></thead><tbody>{standings}</tbody></table>
<ul class="findings">{findings}</ul>

<section><div class="chart-head"><h2>Cumulative discounted profit, EUR M</h2><div class="legend">{legend}</div></div>{main_chart}
<div class="small">{small}</div></section>

<section><h2>Key moments</h2><ul class="moments">{moments}</ul></section>

{dm}

<section><h2>Health</h2><p class="health {health_cls}">{health_head}</p>{health}</section>

<section>
<details class="detail"><summary>Final state of each firm</summary><div class="scroll"><table><thead><tr><th>Firm</th>{fhead}</tr></thead><tbody>{fbody}</tbody></table></div></details>
<details class="detail"><summary>Every month</summary><div class="scroll"><table class="tl"><thead><tr><th class="num">Month</th><th>Drawn scenario</th>{th_firms}</tr></thead><tbody>{timeline}</tbody></table></div></details>
<details class="detail"><summary>All health checks</summary><table>{health_all}</table></details>
</section>
<footer>Generated from the run's export folder, exported {exported} UTC. Money in EUR million; one round is one month.</footer>
</main><div id="tt"></div>
<script>
(function(){{var tt=document.getElementById('tt');document.querySelectorAll('svg').forEach(function(svg){{var xh=svg.querySelector('.xhair');
svg.querySelectorAll('.hit').forEach(function(h){{h.addEventListener('mousemove',function(e){{tt.innerHTML=h.getAttribute('data-tip');tt.style.display='block';
var x=e.clientX+14;if(x+tt.offsetWidth>innerWidth-8)x=e.clientX-tt.offsetWidth-14;tt.style.left=x+'px';tt.style.top=(e.clientY+14)+'px';
if(xh){{xh.setAttribute('x1',h.dataset.x);xh.setAttribute('x2',h.dataset.x);xh.style.opacity=1}}}});
h.addEventListener('mouseleave',function(){{tt.style.display='none';if(xh)xh.style.opacity=0}})}})}})}})();
</script></body></html>"""


def write_report(run_dir, out=None):
    exp = os.path.join(run_dir, "export")
    out = out or os.path.join(exp, "report.html")
    page = build(run_dir)
    with open(out, "w") as fh:
        fh.write(page)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("--out")
    a = ap.parse_args()
    print(write_report(a.run_dir, a.out))


if __name__ == "__main__":
    main()
