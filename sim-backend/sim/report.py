"""Automated run report: one self-contained HTML page from a run's export folder.

  python tools/report_run.py runs/<run_id>            # writes runs/<run_id>/export/report.html
  python tools/report_run.py runs/<run_id> --out x.html

Reads only the export files (docs/output-protocol.md), so it works for any run, old or new, DM on or off.
Layout, most important first:
  1. Verdict: who leads, by how much, plus 3-6 findings written by rules from the data
  2. Four charts: NPV race, market share, price, cash
  3. Turning points: the rounds whose chosen scenario moved the firms most, as story cards
  4. Moves vs outcomes (DM runs): how often moves delivered, against the code odds
  5. Health checks: LLM fallbacks, die-check repairs, probability warnings, solver, cost
  6. Details: final state per firm, and the full round-by-round timeline (collapsed)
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
def line_chart(cid, title, sub, data, firms, yfmt, unit, zero_line=False, w=560, h=220):
    pts = [(t, v) for f in firms for t, v in data[f] if v is not None]
    if not pts:
        return ""
    xs = sorted({t for t, _ in pts})
    lo, hi = min(v for _, v in pts), max(v for _, v in pts)
    if zero_line:
        lo, hi = min(lo, 0), max(hi, 0)
    if hi - lo < 1e-9:
        lo, hi = lo - 1, hi + 1
    pad = (hi - lo) * 0.08
    lo, hi = lo - pad, hi + pad
    L, R, T, B = 52, 52, 10, 26
    X = lambda t: L + (w - L - R) * ((t - xs[0]) / max(1, xs[-1] - xs[0]))   # noqa: E731
    Y = lambda v: T + (h - T - B) * (1 - (v - lo) / (hi - lo))               # noqa: E731
    ticks = _nice_ticks(lo, hi, 4)
    g = [f'<line class="grid" x1="{L}" x2="{w - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}"/>'
         f'<text class="tick" x="{L - 6}" y="{Y(v) + 4:.1f}" text-anchor="end">{esc(yfmt(v))}</text>' for v in ticks]
    if zero_line and lo < 0 < hi:
        g.append(f'<line class="axis" x1="{L}" x2="{w - R}" y1="{Y(0):.1f}" y2="{Y(0):.1f}"/>')
    step = max(1, round(len(xs) / 6))
    g += [f'<text class="tick" x="{X(t):.1f}" y="{h - 8}" text-anchor="middle">{t}</text>' for t in xs[::step]]
    lines, ends = [], []
    for i, f in enumerate(firms):
        d = [(t, v) for t, v in data[f] if v is not None]
        if not d:
            continue
        path = " ".join(f"{'M' if j == 0 else 'L'}{X(t):.1f},{Y(v):.1f}" for j, (t, v) in enumerate(d))
        lines.append(f'<path class="ln s{i}" d="{path}"/>')
        ends.append((Y(d[-1][1]), f, i, d[-1][1]))
    ends.sort()
    last_y = -99
    for y, f, i, v in ends:       # direct labels at line ends, nudged apart
        y = max(y, last_y + 13)
        last_y = y
        lines.append(f'<text class="end" x="{w - R + 6}" y="{y + 4:.1f}">{esc(f)}</text>')
    tips = []
    xw = (w - L - R) / max(1, len(xs) - 1)
    for t in xs:
        rows = "".join(f"<div><i class='sw s{i}'></i>{esc(f)} <b>{esc(yfmt(dict(data[f]).get(t)))}{esc(unit)}</b></div>"
                       for i, f in enumerate(firms) if dict(data[f]).get(t) is not None)
        tips.append(f'<rect class="hit" x="{X(t) - xw / 2:.1f}" y="{T}" width="{xw:.1f}" height="{h - T - B}" '
                    f'data-x="{X(t):.1f}" data-tip="{esc(f"<div class=tt-h>Month {t}</div>" + rows)}"/>')
    return (f'<figure class="card chart" id="{cid}"><figcaption><h3>{esc(title)}</h3><p>{esc(sub)}</p></figcaption>'
            f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">{"".join(g)}'
            f'<line class="xhair" x1="0" x2="0" y1="{T}" y2="{h - B}"/>{"".join(lines)}{"".join(tips)}</svg></figure>')


def _nice_ticks(lo, hi, n):
    import math
    span = hi - lo
    raw = span / n
    mag = 10 ** math.floor(math.log10(raw))
    step = min((m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw), default=mag * 10)
    start = math.ceil(lo / step) * step
    out, v = [], start
    while v <= hi + 1e-12:
        out.append(round(v, 10))
        v += step
    return out


def band_bars(exp, got, n):
    """Expected (code odds) vs realised outcome share per band, as paired horizontal bars."""
    rows = []
    for k in ("success", "success_with_cost", "partial", "failure"):
        e, g = exp.get(k, 0), got.get(k, 0)
        rows.append(f'<div class="bb"><span class="bb-l"><i class="dot {TAG_CLASS[k]}"></i>{esc(TAG_LABEL[k])}</span>'
                    f'<span class="bb-bars"><span class="bar exp" style="width:{100 * e:.1f}%" title="code odds {100 * e:.0f}%"></span>'
                    f'<span class="bar got" style="width:{100 * g:.1f}%" title="happened {100 * g:.0f}%"></span></span>'
                    f'<span class="bb-v">{fmt(100 * g, 0)}% <small>vs {fmt(100 * e, 0)}%</small></span></div>')
    return (f'<div class="bands">{"".join(rows)}<p class="legend"><span><i class="bar exp key"></i>code odds</span>'
            f'<span><i class="bar got key"></i>what happened</span> · {n} funded moves</p></div>')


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

    # ---- verdict tiles
    tiles = []
    for pos, f in enumerate(rank, 1):
        i = firms.index(f)
        s_last = share[f][-1][1] if share[f] else None
        c_last = cash[f][-1][1] if cash[f] else None
        tiles.append(f'<div class="tile"><div class="tile-h"><i class="sw s{i}"></i>{esc(f)}<span class="rank">#{pos}</span></div>'
                     f'<div class="hero">{fmt(fin[f])}<small> M EUR</small></div><div class="tile-sub">cumulative discounted profit</div>'
                     f'<div class="tile-row"><span>share <b>{fmt(100 * s_last, 1) if s_last is not None else "–"}%</b></span>'
                     f'<span>cash <b>{fmt(c_last, 0)} M</b></span></div></div>')
    find = findings(man, ts, rounds, decisions, firms, npv, share, price, cash)
    icon = {"lead": "★", "info": "•", "warn": "!"}
    find_html = "".join(f'<li class="f-{k}"><span class="fi">{icon[k]}</span><span>{t}</span></li>' for k, t in find)

    # ---- charts
    charts = "".join([
        line_chart("c-npv", "Cumulative discounted profit", "EUR M; who is winning over time", npv, firms,
                   lambda v: fmt(v, 0), " M", zero_line=True),
        line_chart("c-share", "Market share", "share of the whole market incl. the outside option", share, firms,
                   lambda v: fmt(100 * v, 1) if v is not None else "–", "%"),
        line_chart("c-price", "Price", "index, start unit cost = 1", price, firms, lambda v: fmt(v, 3), ""),
        line_chart("c-cash", "Cash", "EUR M; spending on moves comes out of this", cash, firms,
                   lambda v: fmt(v, 0), " M", zero_line=True),
    ])

    # ---- turning points: rounds whose month-on-month profit moved most, or whose chosen scenario previewed most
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
    rk = sorted((r["round"] for r in rounds), key=swing, reverse=True)[:5]
    cards = []
    for t in sorted(rk):
        r = next(x for x in rounds if x["round"] == t)
        sc = scen_by_round.get(t, {})
        allsc = sc.get("scenarios", [])
        ch = next((s for s in allsc if s.get("scenario_id") == r.get("chosen_scenario")), {})
        prob = (r.get("probabilities") or {}).get(r.get("chosen_scenario"))
        opts = "".join(f'<span class="opt{" on" if s.get("scenario_id") == r.get("chosen_scenario") else ""}" '
                       f'style="flex:{max(0.04, s.get("probability") or 0):.3f}" title="{esc(s.get("title"))}: '
                       f'{fmt(100 * (s.get("probability") or 0), 0)}%"></span>' for s in allsc)
        mv = []
        for f in firms:
            d = dec_by[f].get(t, {})
            tag = d.get("dm_outcome") if dm_on else None
            chip = (f'<span class="chip {TAG_CLASS[tag]}">{esc(TAG_LABEL[tag])}</span>' if dm_on and not d.get("no_roll")
                    else ('<span class="chip muted">No roll</span>' if dm_on else ""))
            bud = f' · {fmt(d.get("budget_eur_m"), 1)} M' if d.get("budget_eur_m") else ""
            mv.append(f'<li><i class="sw s{firms.index(f)}"></i><b>{esc(f)}</b> {esc(short(d.get("move") or (r.get("moves") or {}).get(f), 120))}'
                      f'<span class="meta">{bud}</span> {chip}</li>')
        cards.append(f'<article class="card story"><div class="story-h"><span class="month">Month {t}</span>'
                     f'<h3>{esc(r.get("chosen_title") or ch.get("title"))}</h3>'
                     f'<span class="p">{fmt(100 * prob, 0) if prob is not None else "–"}% likely</span></div>'
                     f'<div class="opts" aria-label="scenario options sized by probability">{opts}</div>'
                     f'<p class="narr">{esc(short(r.get("chosen_narrative") or ch.get("narrative"), 380))}</p>'
                     f'<ul class="moves">{"".join(mv)}</ul></article>')

    # ---- moves vs outcomes (DM)
    dm_html = ""
    if dm_on:
        rolls = [d for f in firms for d in decisions.get(f, []) if d.get("dm_outcome")]
        if rolls:
            n = len(rolls)
            got = {k: sum(d["dm_outcome"] == k for d in rolls) / n for k in TAG_LABEL if k}
            exp_ = {k: sum(d.get(f"dm_odds_{k}") or 0 for d in rolls) / n for k in TAG_LABEL if k}
            per = []
            for f in firms:
                rf = [d for d in decisions.get(f, []) if d.get("dm_outcome")]
                if not rf:
                    continue
                spent = sum(d.get("budget_eur_m") or 0 for d in decisions.get(f, []))
                ok = sum(d["dm_outcome"] in ("success", "success_with_cost") for d in rf)
                per.append(f'<tr><td><i class="sw s{firms.index(f)}"></i>{esc(f)}</td><td class="num">{len(rf)}</td>'
                           f'<td class="num">{ok}</td><td class="num">{fmt(100 * sum((d.get("dm_odds_success") or 0) + (d.get("dm_odds_success_with_cost") or 0) for d in rf) / len(rf), 0)}%</td>'
                           f'<td class="num">{fmt(sum(d.get("dm_coverage") or 0 for d in rf) / len(rf), 2)}</td>'
                           f'<td class="num">{fmt(spent, 0)} M</td></tr>')
            dm_html = (f'<section><h2>Moves vs outcomes</h2><p class="lede">Code sets the odds from budget against the list price '
                       f'(coverage) and the firm\'s stocks; the drawn scenario decides what happened.</p>'
                       f'<div class="grid2"><div class="card">{band_bars(exp_, got, n)}</div>'
                       f'<div class="card"><table><thead><tr><th>Firm</th><th class="num">Funded moves</th><th class="num">Delivered</th>'
                       f'<th class="num">Odds said</th><th class="num">Avg coverage</th><th class="num">Budget spent</th></tr></thead>'
                       f'<tbody>{"".join(per)}</tbody></table><p class="note">Coverage = budget ÷ list price of the aim. '
                       f'Below 1 the firm is under-funding what it aims for.</p></div></div></section>')

    # ---- health checks
    fb = sum(r.get("llm_fallbacks") or 0 for r in rounds)
    calls = sum(r.get("llm_calls") or 0 for r in rounds)
    pw = sum(bool(r.get("probability_warning")) for r in rounds)
    dmfb = sum(bool(r.get("decision_model_fallback_used")) for r in rounds)
    solver_bad = sum(m.get("solver_converged") is False for m in markets)
    templ = sum(any(s.get("source") == "template" for s in sc.get("scenarios", [])) for sc in scen)
    cost = man.get("llm_cost_usd") or 0
    nR = max(1, len(rounds))
    checks = [
        ("LLM calls that fell back to a default", fb, calls, fb == 0, fb / max(1, calls) < 0.05),
        ("Rounds using a code template scenario", templ, nR, templ == 0, templ / nR < 0.05),
        ("Rounds with a probability warning", pw, nR, pw == 0, pw / nR < 0.1),
        ("Rounds where the decision model fell back", dmfb, nR, dmfb == 0, dmfb / nR < 0.1),
        ("Price solver did not converge", solver_bad, len(markets) or 1, solver_bad == 0, False),
    ]
    chk = []
    for label, k, n, good, ok in checks:
        cls, ic = ("good", "✓") if good else (("warn", "!") if ok else ("crit", "✕"))
        chk.append(f'<li><span class="chip {cls}">{ic}</span><span>{esc(label)}</span><b>{k} / {n}</b></li>')
    cpr = cost / nR
    chk.append(f'<li><span class="chip {"good" if cpr <= 0.01 else "warn"}">{"✓" if cpr <= 0.01 else "!"}</span>'
               f'<span>LLM cost</span><b>USD {cost:.3f} · {cpr:.4f} per round</b></li>')

    # ---- details: final state
    def at(col, f):
        rows = [r for r in ts if r["firm_id"] == f and r["round"] == last]
        return rows[0].get(col) if rows else None

    def first(col, f):
        rows = [r for r in ts if r["firm_id"] == f]
        return min(rows, key=lambda r: r["round"]).get(col) if rows else None
    cols = [("Price", "price", 3, 1), ("Share %", "share", 2, 100), ("Profit / month", "profit_total", 2, 1),
            ("Cash", "stock_cash", 0, 1), ("Capacity", "stock_capacity", 1, 1), ("Utilisation %", "utilisation", 0, 100),
            ("Knowledge", "stock_knowledge", 0, 1), ("Customer base", "stock_customer_base", 2, 1)]
    head = "".join(f'<th class="num">{esc(c[0])}</th>' for c in cols)
    body = ""
    for f in firms:
        tds = ""
        for _, col, d, k in cols:
            v1, v0 = at(col, f), first(col, f)
            ch = "" if v1 is None or v0 in (None, 0) else f'<small class="{"up" if v1 >= v0 else "down"}">{signed(100 * (v1 / v0 - 1), 0, "%")}</small>'
            tds += f'<td class="num">{fmt(None if v1 is None else v1 * k, d)} {ch}</td>'
        body += f'<tr><td><i class="sw s{firms.index(f)}"></i>{esc(f)}</td>{tds}</tr>'

    # ---- details: timeline
    tl = []
    for r in rounds:
        t = r["round"]
        cells = ""
        for f in firms:
            d = dec_by[f].get(t, {})
            tag = d.get("dm_outcome")
            dot = f'<i class="dot {TAG_CLASS[tag]}" title="{esc(TAG_LABEL[tag])}"></i>' if dm_on else ""
            cells += f'<td>{dot}{esc(short(d.get("move") or (r.get("moves") or {}).get(f), 70))}</td>'
        prob = (r.get("probabilities") or {}).get(r.get("chosen_scenario"))
        tl.append(f'<tr><td class="num">{t}</td><td><b>{esc(r.get("chosen_title"))}</b> '
                  f'<small>{fmt(100 * prob, 0) if prob is not None else "–"}%</small></td>{cells}</tr>')

    css_firms = ""
    for i, (lc, dc) in enumerate(FIRM_COLORS[: len(firms)]):
        css_firms += f".s{i}{{--c:{lc}}}"
    dark_firms = "".join(f".s{i}{{--c:{dc}}}" for i, (_, dc) in enumerate(FIRM_COLORS[: len(firms)]))

    status = "complete" if man.get("status") == "complete" else f"in progress ({man.get('rounds_completed')} of {man.get('rounds_planned')} months)"
    sub = (f"{man.get('rounds_completed')} months · {len(firms)} firms · "
           f"{'DM on' if dm_on else 'legacy strategy layer'} · decision model {esc(man.get('decision_model'))} · "
           f"firm LLM {esc(man.get('llm_model') or 'mock')} · USD {cost:.3f}")
    return TEMPLATE.format(
        title=esc(f"Run report {man['run_id']}"), run_id=esc(man["run_id"]), status=esc(status), sub=sub,
        exported=esc(man.get("exported_at", "")[:16].replace("T", " ")), tiles="".join(tiles), findings=find_html,
        charts=charts, cards="".join(cards), dm=dm_html, checks="".join(chk), fhead=head, fbody=body,
        th_firms="".join(f"<th>{esc(f)}</th>" for f in firms), timeline="".join(tl),
        css_firms=css_firms, dark_firms=dark_firms)


TEMPLATE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><style>
:root{{color-scheme:light;--page:#f9f9f9;--surface:#fff;--ink:#191919;--ink2:#666;--grid:#e7e7e7;--axis:#c2c2c2;--ring:rgba(11,11,11,.10);
--good:#0aac23;--warn:#fbb315;--serious:#f18a59;--crit:#dc3c3d;--muted:#c2c2c2;--up:#006c10;--down:#c62f30}}
{css_firms}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{color-scheme:dark;--page:#0b0b0b;--surface:#191919;--ink:#efefef;--ink2:#9c9c9c;--grid:#303030;--axis:#474747;--ring:rgba(255,255,255,.10);--muted:#474747;--up:#53c556;--down:#eb6263}}
:root:not([data-theme="light"]) {dark_firms}}}
:root[data-theme="dark"]{{color-scheme:dark;--page:#0b0b0b;--surface:#191919;--ink:#efefef;--ink2:#9c9c9c;--grid:#303030;--axis:#474747;--ring:rgba(255,255,255,.10);--muted:#474747;--up:#53c556;--down:#eb6263}}
:root[data-theme="dark"] {dark_firms}
*{{box-sizing:border-box}}body{{margin:0;background:var(--page);color:var(--ink);font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}}
main{{max-width:1120px;margin:0 auto;padding:24px 16px 64px}}h1{{font-size:26px;margin:0}}h2{{font-size:19px;margin:36px 0 4px}}h3{{font-size:15px;margin:0}}
.sub{{color:var(--ink2);margin:4px 0 0}}.lede{{color:var(--ink2);margin:0 0 12px}}
.card{{background:var(--surface);border-radius:12px;box-shadow:0 0 0 1px var(--ring);padding:16px}}
.tiles{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin-top:20px}}
.tile{{background:var(--surface);border-radius:12px;box-shadow:0 0 0 1px var(--ring);padding:14px 16px}}
.tile-h{{display:flex;align-items:center;gap:8px;font-weight:600}}.rank{{margin-left:auto;color:var(--ink2);font-weight:500}}
.hero{{font-size:32px;font-weight:650;margin-top:6px}}.hero small{{font-size:14px;color:var(--ink2);font-weight:500}}
.tile-sub{{color:var(--ink2);font-size:13px}}.tile-row{{display:flex;gap:16px;margin-top:8px;font-size:13px;color:var(--ink2)}}.tile-row b{{color:var(--ink)}}
.findings{{list-style:none;padding:0;margin:16px 0 0;display:grid;gap:6px}}.findings li{{display:flex;gap:10px;background:var(--surface);box-shadow:0 0 0 1px var(--ring);border-radius:10px;padding:9px 12px}}
.fi{{width:20px;height:20px;border-radius:50%;flex:none;display:grid;place-items:center;font-size:12px;font-weight:700;color:#fff;background:var(--ink2)}}
.f-lead .fi{{background:var(--good)}}.f-warn .fi{{background:var(--warn);color:#0b0b0b}}
.sw{{display:inline-block;width:10px;height:10px;border-radius:3px;background:var(--c);flex:none;margin-right:6px;vertical-align:-1px}}
.charts{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,480px),1fr));gap:12px}}
.chart figcaption p{{margin:0 0 6px;color:var(--ink2);font-size:13px}}figure{{margin:0;position:relative}}svg{{width:100%;height:auto;display:block;overflow:visible}}
.grid{{stroke:var(--grid);stroke-width:1}}.axis{{stroke:var(--axis);stroke-width:1}}.tick{{fill:var(--ink2);font-size:11px;font-variant-numeric:tabular-nums}}
.ln{{fill:none;stroke:var(--c);stroke-width:2;stroke-linejoin:round;stroke-linecap:round}}.end{{fill:var(--ink2);font-size:11px;font-weight:600}}
.hit{{fill:transparent}}.xhair{{stroke:var(--axis);stroke-width:1;opacity:0}}
#tt{{position:fixed;pointer-events:none;background:var(--surface);color:var(--ink);box-shadow:0 0 0 1px var(--ring),0 4px 14px rgba(0,0,0,.15);border-radius:8px;padding:8px 10px;font-size:12px;display:none;z-index:9;min-width:120px}}
.tt-h{{font-weight:650;margin-bottom:2px}}#tt .sw{{width:8px;height:8px}}
.stories{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:12px}}
.story-h{{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 10px}}.month{{font-size:12px;font-weight:650;color:var(--ink2);text-transform:uppercase;letter-spacing:.04em}}
.story-h .p{{margin-left:auto;font-size:12px;color:var(--ink2)}}.story-h h3{{flex-basis:100%}}
.opts{{display:flex;gap:2px;height:6px;margin:10px 0}}.opt{{background:var(--grid);border-radius:3px}}.opt.on{{background:var(--ink)}}
.narr{{margin:0 0 10px;font-size:14px}}.moves{{list-style:none;padding:0;margin:0;display:grid;gap:6px;font-size:13px}}
.meta{{color:var(--ink2)}}.chip{{display:inline-block;font-size:11px;font-weight:600;border-radius:999px;padding:1px 8px;margin-left:4px;color:#fff;background:var(--muted)}}
.chip.good{{background:var(--good)}}.chip.warn{{background:var(--warn);color:#0b0b0b}}.chip.serious{{background:var(--serious);color:#0b0b0b}}.chip.crit{{background:var(--crit)}}.chip.muted{{color:var(--ink)}}
.dot{{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px;background:var(--muted)}}.dot.good{{background:var(--good)}}.dot.warn{{background:var(--warn)}}.dot.serious{{background:var(--serious)}}.dot.crit{{background:var(--crit)}}
.grid2{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:12px}}
.bb{{display:grid;grid-template-columns:170px 1fr 92px;align-items:center;gap:10px;margin:8px 0;font-size:13px}}
.bb-bars{{display:grid;gap:2px}}.bar{{display:block;height:8px;border-radius:0 4px 4px 0;min-width:2px}}.bar.exp{{background:var(--axis)}}.bar.got{{background:var(--ink)}}
.bb-v{{text-align:right;font-variant-numeric:tabular-nums}}.bb-v small{{color:var(--ink2)}}.legend{{color:var(--ink2);font-size:12px;display:flex;gap:14px;flex-wrap:wrap;margin:10px 0 0}}
.bar.key{{display:inline-block;width:14px;height:8px;margin-right:5px;vertical-align:0}}
.checks{{list-style:none;padding:0;margin:0;display:grid;gap:6px}}.checks li{{display:grid;grid-template-columns:28px 1fr auto;align-items:center;gap:8px;font-size:14px}}
.checks .chip{{margin:0;text-align:center;padding:1px 0}}
table{{width:100%;border-collapse:collapse;font-size:13px}}th{{text-align:left;color:var(--ink2);font-weight:600;border-bottom:1px solid var(--axis);padding:6px 8px}}
td{{border-bottom:1px solid var(--grid);padding:6px 8px;vertical-align:top}}td:first-child{{white-space:nowrap}}.num{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}}
small.up{{color:var(--up)}}small.down{{color:var(--down)}}.note{{color:var(--ink2);font-size:12px;margin:8px 0 0}}
details{{margin-top:12px}}summary{{cursor:pointer;font-weight:600}}.scroll{{overflow-x:auto}}
.timeline td{{min-width:160px}}.timeline td:first-child{{min-width:0}}
footer{{color:var(--ink2);font-size:12px;margin-top:40px}}
</style></head><body><main>
<header><h1>Run {run_id}</h1><p class="sub">{sub}</p><p class="sub">Status: {status} · exported {exported} UTC</p></header>
<section><div class="tiles">{tiles}</div><ul class="findings">{findings}</ul></section>
<section><h2>How the run unfolded</h2><p class="lede">Hover a chart for the values in each month.</p><div class="charts">{charts}</div></section>
<section><h2>Turning points</h2><p class="lede">The months whose drawn scenario moved the firms most. The strip shows every option, sized by its probability; the dark one happened.</p><div class="stories">{cards}</div></section>
{dm}
<section><h2>Health checks</h2><p class="lede">Is this run trustworthy? Green means clean, amber means small, red means look closer.</p><div class="card"><ul class="checks">{checks}</ul></div></section>
<section><h2>Details</h2>
<div class="card scroll"><h3>Final state, with change since month 1</h3><table><thead><tr><th>Firm</th>{fhead}</tr></thead><tbody>{fbody}</tbody></table></div>
<details class="card"><summary>Every month: the drawn scenario and each firm's move</summary><div class="scroll"><table class="timeline"><thead><tr><th class="num">Month</th><th>Drawn scenario</th>{th_firms}</tr></thead><tbody>{timeline}</tbody></table></div></details>
</section>
<footer>Generated by tools/report_run.py from the run's export folder (protocol supergut-sim-output). Money in EUR million; one round is one month.</footer>
</main><div id="tt"></div>
<script>
(function(){{var tt=document.getElementById('tt');document.querySelectorAll('svg').forEach(function(svg){{var xh=svg.querySelector('.xhair');
svg.querySelectorAll('.hit').forEach(function(h){{h.addEventListener('mousemove',function(e){{tt.innerHTML=h.getAttribute('data-tip');tt.style.display='block';
var x=e.clientX+14,y=e.clientY+14;if(x+tt.offsetWidth>innerWidth-8)x=e.clientX-tt.offsetWidth-14;tt.style.left=x+'px';tt.style.top=y+'px';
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
