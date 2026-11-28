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
FOCUS = {"capacity": "capacity", "appeal": "product (R&D)", "marginal_cost": "unit cost", "fixed_cost": "overheads",
         "customer_base": "customers", "market_access": "market reach"}


def steady(row):
    """Recurring monthly profit: total profit without one-off money (move spending, overruns, windfalls)."""
    return (row.get("profit_total") or 0) - (row.get("wildcard_one_offs") or 0)


def delivered_value(tag, allot, budget, cfg_dm):
    if tag in ("success", "success_with_cost"):
        return allot
    if tag == "partial":
        return cfg_dm.get("partial_share", 0.5) * allot
    return min(cfg_dm.get("fail_forward_share", 0.1) * budget, allot)


def grid(rounds, firms, dec_by, dm_on, scen_by_round):
    """The run at a glance: one column per month. Top row: how likely the drawn scenario was.
    One row per firm: how its move turned out (DM) or whether it moved."""
    months = [r["round"] for r in rounds]
    cw, ch, lw, gap = 14, 18, 112, 2
    w = lw + len(months) * (cw + gap)
    rows = [("Drawn scenario", None)] + [(f, f) for f in firms]
    h = len(rows) * (ch + 6) + 22
    out = []
    for j, (label, f) in enumerate(rows):
        y = j * (ch + 6)
        out.append(f'<text class="glabel" x="0" y="{y + 13}">{esc(label)}</text>')
        for k, r in enumerate(rounds):
            t, x = r["round"], lw + k * (cw + gap)
            if f is None:
                p = (r.get("probabilities") or {}).get(r.get("chosen_scenario"))
                cls = "lik-hi" if p is not None and p >= 0.30 else ("lik-mid" if p is not None and p >= 0.10 else "lik-lo")
                tip = (f"<div class=tt-h>Month {t}</div><div>{esc(r.get('chosen_title'))}</div>"
                       f"<div>{'–' if p is None else f'{100 * p:.0f}% likely'}</div>")
            else:
                d = dec_by[f].get(t, {})
                tag = d.get("dm_outcome") if dm_on else None
                cls = ("o-" + TAG_CLASS[tag]) if dm_on and not d.get("no_roll") else "o-none"
                if not dm_on:
                    cls = "o-moved"
                odds = ""
                if dm_on and not d.get("no_roll") and tag:
                    odds = f" (odds {100 * (d.get(f'dm_odds_{tag}') or 0):.0f}%)"
                tip = (f"<div class=tt-h>Month {t} · {esc(f)}</div><div>{esc(short(d.get('move') or (r.get('moves') or {}).get(f), 110))}</div>"
                       + (f"<div><b>{esc(TAG_LABEL[tag] if not d.get('no_roll') else 'Small action, no roll')}</b>{esc(odds)}</div>" if dm_on else ""))
            out.append(f'<rect class="cell {cls} hit2" x="{x}" y="{y}" width="{cw}" height="{ch}" rx="3" data-tip="{esc(tip)}"/>')
    step = 5 if len(months) > 20 else 1
    for k, t in enumerate(months):
        if t == 1 or t % step == 0:
            out.append(f'<text class="tick" x="{lw + k * (cw + gap) + cw / 2}" y="{h - 4}" text-anchor="middle">{t}</text>')
    return f'<div class="scroll"><svg class="grid-svg" viewBox="0 0 {w} {h}" style="min-width:{min(w, 900)}px">{"".join(out)}</svg></div>'


def build(run_dir):
    exp = os.path.join(run_dir, "export") if os.path.isdir(os.path.join(run_dir, "export")) else run_dir
    man = load(exp, "manifest.json") or sys.exit(f"no manifest.json in {exp}")
    ts = load(exp, "timeseries.json", [])
    rounds = load(exp, "rounds.json", [])
    scen = load(exp, "scenarios.json", [])
    decisions = load(exp, "decisions.json", {})
    markets = load(exp, "markets.json", [])
    cfg = load(exp, "config.json", {}) or {}
    cfg_dm = cfg.get("dm", {})
    firms = man["firms"]
    m0 = man["markets"][0]
    dm_on = any(d.get("dm_level") for f in firms for d in decisions.get(f, []))
    ivs = [r for r in rounds if r.get("interventions")]
    human = ("" if not man.get("controls_used") else
             '<section><h2>Human interventions</h2><p class="muted">Moves and shocks a person entered '
             '(docs/control-protocol.md). Human moves were priced by the same rules as the firms\' own moves.</p><ul>'
             + "".join(f"<li>Month {r['round']}: {esc(line)}</li>" for r in ivs for line in r["interventions"])
             + "</ul></section>\n")
    dec_by = {f: {d["round"]: d for d in decisions.get(f, [])} for f in firms}
    scen_by_round = {s["round"]: s for s in scen}
    cost = man.get("llm_cost_usd") or 0
    nR = max(1, len(rounds))
    last = max((r["round"] for r in ts), default=0)
    disc = (cfg.get("strategy", {}) or {}).get("discount_rate_yr") or cfg.get("discount_rate_yr") or 0.08
    rm = (1 + disc) ** (1 / 12) - 1

    # ---- value created: profit so far + the business it now owns, against standing still from month 1
    by = {f: sorted((r for r in ts if r["firm_id"] == f and r["market_id"] == m0), key=lambda r: r["round"]) for f in firms}
    val = {}
    for f in firms:
        rs = by[f]
        if not rs:
            continue
        e0 = steady(rs[0])
        tail = rs[-3:]
        e1 = sum(steady(r) for r in tail) / len(tail)
        dfac = (rs[-1]["profit_discounted"] / rs[-1]["profit_total"]) if rs[-1].get("profit_total") else (1 + rm) ** -last
        start_value = e0 / rm                                  # hold course forever from month 1
        now_value = rs[-1]["npv_cumulative"] + dfac * e1 / rm  # what happened + the business it now owns
        spent = sum((d.get("budget_eur_m") or 0) for d in decisions.get(f, []))
        val[f] = {"e0": e0, "e1": e1, "created": now_value - start_value, "spent": spent,
                  "share0": rs[0]["share"], "share1": rs[-1]["share"]}
    rank = sorted(val, key=lambda f: -val[f]["created"])

    # ---- what each firm did and how its moves turned out
    did = {}
    for f in firms:
        ds = decisions.get(f, [])
        focus = {}
        for d in ds:
            for a in d.get("dm_aim") or []:
                focus[a.get("input")] = focus.get(a.get("input"), 0) + (d.get("budget_eur_m") or 0) / max(1, len(d.get("dm_aim")))
        tops = [FOCUS.get(k, k) for k, _ in sorted(focus.items(), key=lambda kv: -kv[1])[:2]]
        rolls = [d for d in ds if d.get("dm_outcome")]
        got = sum(d["dm_outcome"] in ("success", "success_with_cost") for d in rolls)
        exp_ok = sum((d.get("dm_odds_success") or 0) + (d.get("dm_odds_success_with_cost") or 0) for d in rolls)
        v_got = sum(delivered_value(d["dm_outcome"], d.get("dm_allotment_eur_m") or 0, d.get("budget_eur_m") or 0, cfg_dm) for d in rolls)
        v_exp = sum(sum((d.get(f"dm_odds_{k}") or 0) * delivered_value(k, d.get("dm_allotment_eur_m") or 0, d.get("budget_eur_m") or 0, cfg_dm)
                        for k in ("success", "success_with_cost", "partial", "failure")) for d in rolls)
        did[f] = {"focus": tops, "n": len(rolls), "got": got, "exp": exp_ok, "v_got": v_got, "v_exp": v_exp}

    # ---- headline sentence
    if rank:
        best, worst = rank[0], rank[-1]
        b, w_ = val[best], val[worst]
        head = (f"<b>{esc(best)}</b> came out best: its monthly earnings went from {fmt(b['e0'])} to {fmt(b['e1'])} M EUR, "
                f"worth {signed(b['created'], 0)} M against standing still.")
        if w_["created"] < 0:
            head += (f" <b>{esc(worst)}</b> lost ground: earnings {fmt(w_['e0'])} → {fmt(w_['e1'])} M, "
                     f"{signed(w_['created'], 0)} M against standing still.")
    else:
        head = ""

    # ---- value table with a diverging bar
    vmax = max([abs(val[f]["created"]) for f in val] + [1])
    vrows = ""
    for f in rank:
        v = val[f]
        i = firms.index(f)
        pct = 50 * abs(v["created"]) / vmax
        bar = (f'<span class="vbar"><span class="vb {"pos" if v["created"] >= 0 else "neg"}" '
               f'style="{"left:50%" if v["created"] >= 0 else f"left:{50 - pct:.1f}%"};width:{pct:.1f}%"></span><span class="vmid"></span></span>')
        focus = ", ".join(did[f]["focus"]) if dm_on and did[f]["focus"] else "–"
        vrows += (f'<tr><td><i class="sw s{i}"></i>{esc(f)}</td><td>{esc(focus)}</td><td class="num">{fmt(v["spent"], 0)}</td>'
                  f'<td class="num">{fmt(v["e0"], 1)} → <b>{fmt(v["e1"], 1)}</b></td>'
                  f'<td class="num">{fmt(100 * v["share0"], 1)} → {fmt(100 * v["share1"], 1)}%</td>'
                  f'<td class="num vcol"><b>{signed(v["created"], 0)}</b></td><td class="barcell">{bar}</td></tr>')

    # ---- expected vs what happened
    exp_html = ""
    if dm_on and any(did[f]["n"] for f in firms):
        n = sum(did[f]["n"] for f in firms)
        g = sum(did[f]["got"] for f in firms) / n
        e = sum(did[f]["exp"] for f in firms) / n
        surprise = [r for r in rounds if ((r.get("probabilities") or {}).get(r.get("chosen_scenario")) or 1) < 0.10]
        if abs(g - e) <= 0.10:
            sent = f"Moves came through about as often as the odds said ({100 * g:.0f}% against {100 * e:.0f}%)."
        elif g > e:
            sent = (f"Moves came through far more often than the odds said: <b>{100 * g:.0f}%</b> of funded moves delivered, "
                    f"against <b>{100 * e:.0f}%</b> expected. The firms were luckier than the rules allow.")
        else:
            sent = f"Moves came through less often than the odds said: <b>{100 * g:.0f}%</b> against <b>{100 * e:.0f}%</b> expected."
        lrows = ""
        for f in firms:
            dd = did[f]
            if not dd["n"]:
                continue
            ratio = dd["v_got"] / dd["v_exp"] if dd["v_exp"] else None
            lrows += (f'<tr><td><i class="sw s{firms.index(f)}"></i>{esc(f)}</td><td class="num">{dd["n"]}</td>'
                      f'<td class="num">{fmt(dd["exp"], 1)}</td><td class="num"><b>{dd["got"]}</b></td>'
                      f'<td class="num">{fmt(dd["v_exp"], 0)}</td><td class="num"><b>{fmt(dd["v_got"], 0)}</b></td>'
                      f'<td class="num">{"–" if ratio is None else f"{ratio:.1f}×"}</td></tr>')
        exp_html = (f'<section><h2>Expected or surprising?</h2><p>{sent} {len(surprise)} of {nR} months drew a scenario '
                    f'the odds gave under 10%.</p>'
                    f'<div class="scroll"><table><thead><tr><th>Firm</th><th class="num">Funded moves</th><th class="num">Expected to deliver</th>'
                    f'<th class="num">Delivered</th><th class="num">Value expected, M</th><th class="num">Value delivered, M</th>'
                    f'<th class="num">Luck</th></tr></thead><tbody>{lrows}</tbody></table></div>'
                    f'<p class="note">Value is at list price: what the delivered capacity, R&amp;D or customers would cost to buy. '
                    f'Luck = delivered ÷ expected; 1.0× is a fair die.</p></section>')

    # ---- surprises: the 3 least likely draws
    sur = sorted(rounds, key=lambda r: (r.get("probabilities") or {}).get(r.get("chosen_scenario")) or 1)[:3]
    sur_html = ""
    for r in sorted(sur, key=lambda r: r["round"]):
        p = (r.get("probabilities") or {}).get(r.get("chosen_scenario"))
        sur_html += (f'<li><span class="m-when">Month {r["round"]}</span><div><b>{esc(r.get("chosen_title"))}</b> '
                     f'<span class="muted">{fmt(100 * p, 0) if p is not None else "–"}% likely</span>'
                     f'<p>{esc(short(r.get("chosen_narrative"), 200))}</p></div></li>')

    # ---- trust
    checks = []
    if dm_on:
        led = [r.get("dm_ledger_ok") for r in rounds if "dm_ledger_ok" in r]
        if led:
            k = sum(not x for x in led)
            checks.append((k == 0, "Money adds up", "every euro spent or delivered is accounted for" if k == 0 else f"{k} months broke the ledger"))
        if did and any(did[f]["n"] for f in firms):
            n = sum(did[f]["n"] for f in firms)
            g = sum(did[f]["got"] for f in firms) / n
            e = sum(did[f]["exp"] for f in firms) / n
            checks.append((abs(g - e) <= 0.10, "Outcomes follow the odds",
                           f"{100 * g:.0f}% delivered against {100 * e:.0f}% expected (pass within ±10 points)"))
        dc = [r.get("dm_die_check_passed") and not r.get("dm_template_filled") for r in rounds if "dm_die_check_passed" in r]
        if dc:
            rate = sum(bool(x) for x in dc) / len(dc)
            checks.append((rate >= 0.95, "Stories follow the rules",
                           f"{100 * rate:.0f}% of months without code repair (pass ≥ 95%)"))
    fb = sum(r.get("llm_fallbacks") or 0 for r in rounds)
    calls = sum(r.get("llm_calls") or 0 for r in rounds)
    checks.append((fb / max(1, calls) < 0.02, "Language models answered", f"{fb} of {calls} calls fell back to a default"))
    sb = sum(m.get("solver_converged") is False for m in markets)
    checks.append((sb == 0, "Prices solved", "every month" if sb == 0 else f"{sb} month{'s' if sb > 1 else ''} did not converge"))
    checks.append((cost / nR <= 0.01, "Cost", f"USD {cost:.3f} in total, {cost / nR:.4f} a month"))
    n_bad = sum(not ok for ok, _, _ in checks)
    trust_head = "Yes, every check passes." if not n_bad else f"Partly: {n_bad} of {len(checks)} checks fail."
    trust = "".join(f'<li class="{"ok" if ok else "bad"}"><span class="mark">{"✓" if ok else "✕"}</span><b>{esc(a)}</b><span class="muted">{esc(b)}</span></li>'
                    for ok, a, b in checks)

    # ---- details
    earn = {f: [(r["round"], steady(r)) for r in by[f]] for f in firms}
    share = series(ts, firms, "share", m0)
    price = series(ts, firms, "price", m0)
    cash = series(ts, firms, "stock_cash")
    c_earn = line_chart("Monthly earnings", earn, firms, lambda v: fmt(v, 1), " M", zero_line=True, h=220)
    smalls = [("Market share", share, lambda v: fmt(100 * v, 1) if v is not None else "–", "%", False),
              ("Price index", price, lambda v: fmt(v, 2), "", False),
              ("Cash, EUR M", cash, lambda v: fmt(v, 0), " M", True)]
    small_html = "".join(f'<figure><figcaption>{esc(a)}</figcaption>{line_chart(a, d, firms, fn, u, zero_line=z, w=360, h=170, ticks_n=3, labels=False)}</figure>'
                         for a, d, fn, u, z in smalls)
    tl = ""
    for r in rounds:
        t = r["round"]
        p = (r.get("probabilities") or {}).get(r.get("chosen_scenario"))
        cells = "".join(f'<td>{esc(short(dec_by[f].get(t, {}).get("move") or (r.get("moves") or {}).get(f), 80))}</td>' for f in firms)
        tl += f'<tr><td class="num">{t}</td><td>{esc(r.get("chosen_title"))} <small>{fmt(100 * p, 0) if p is not None else "–"}%</small></td>{cells}</tr>'

    legend_firms = "".join(f'<span><i class="sw s{i}"></i>{esc(f)}</span>' for i, f in enumerate(firms))
    if dm_on:
        gkey = "".join(f'<span><i class="key o-{TAG_CLASS[k]}"></i>{esc(TAG_LABEL[k])}</span>' for k in ("success", "success_with_cost", "partial", "failure")) \
            + '<span><i class="key o-none"></i>Small action, no roll</span>'
    else:
        gkey = '<span><i class="key o-moved"></i>Move made</span>'
    gkey = ('<span><i class="key lik-hi"></i>Likely (30%+)</span><span><i class="key lik-mid"></i>Possible (10–30%)</span>'
            '<span><i class="key lik-lo"></i>Surprise (under 10%)</span><span class="sep"></span>') + gkey

    css_firms = "".join(f".s{i}{{--c:{lc}}}" for i, (lc, _) in enumerate(FIRM_COLORS[: len(firms)]))
    dark_firms = "".join(f".s{i}{{--c:{dc}}}" for i, (_, dc) in enumerate(FIRM_COLORS[: len(firms)]))
    status = "" if man.get("status") == "complete" else f" (in progress, {man.get('rounds_completed')} of {man.get('rounds_planned')})"
    meta = (f"{man.get('rounds_completed')} months{status} · {len(firms)} firms · "
            f"{'DM on' if dm_on else 'legacy strategy layer'} · firms on {esc(man.get('llm_model') or 'mock')}")
    return TEMPLATE.format(
        title=esc(f"Run {man['run_id']}"), run_id=esc(man["run_id"]), meta=meta, head=head, vrows=vrows,
        grid=grid(rounds, firms, dec_by, dm_on, scen_by_round), gkey=gkey, expected=exp_html, surprises=sur_html,
        trust_head=trust_head, trust=trust, c_earn=c_earn, small=small_html, legend=legend_firms,
        th_firms="".join(f"<th>{esc(f)}</th>" for f in firms), timeline=tl, disc=f"{100 * disc:.0f}",
        exported=esc(man.get("exported_at", "")[:16].replace("T", " ")), css_firms=css_firms, dark_firms=dark_firms,
        human=human)


TEMPLATE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{title}</title><meta name="claude:viewport-fit-sides" content="cover"><style>
/* one reading column answering three questions in order: what happened, expected or not, can we trust it */
:root{{color-scheme:light;--bg:#f7f7f5;--paper:#fff;--ink:#1c1c1a;--ink2:#6b6b66;--line:#e6e5e0;--axis:#c4c3bd;
--good:#0aac23;--warn:#e0a000;--serious:#f18a59;--crit:#dc3c3d;--none:#dddcd6;--pos:#0b8a1f;--neg:#d23a3b;
--lik-hi:#1c1c1a;--lik-mid:#8f8e88;--lik-lo:#fbb315}}
{css_firms}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{color-scheme:dark;--bg:#121211;--paper:#1b1b1a;--ink:#ecebe6;--ink2:#9d9c96;--line:#2e2e2c;--axis:#4a4a47;--none:#34342f;--pos:#53c556;--neg:#eb6263;--lik-hi:#ecebe6;--lik-mid:#77766f}}
:root:not([data-theme="light"]) {dark_firms}}}
:root[data-theme="dark"]{{color-scheme:dark;--bg:#121211;--paper:#1b1b1a;--ink:#ecebe6;--ink2:#9d9c96;--line:#2e2e2c;--axis:#4a4a47;--none:#34342f;--pos:#53c556;--neg:#eb6263;--lik-hi:#ecebe6;--lik-mid:#77766f}}
:root[data-theme="dark"] {dark_firms}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif;
padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}}
main{{max-width:860px;margin:0 auto;padding-block:40px 72px}}
h1{{font-size:24px;letter-spacing:-.01em;margin:0}}h2{{font-size:18px;margin:0 0 8px}}
.meta{{color:var(--ink2);font-size:13px;margin:6px 0 0}}section{{margin-top:48px}}p{{margin:0 0 10px}}
.head{{font-size:18px;line-height:1.5;margin:26px 0 18px;max-width:62ch}}
.muted{{color:var(--ink2)}}.note{{color:var(--ink2);font-size:12px;margin-top:8px}}
table{{width:100%;border-collapse:collapse;font-size:14px}}th{{text-align:left;color:var(--ink2);font-weight:500;font-size:12px;padding:6px 10px;border-bottom:1px solid var(--axis);vertical-align:bottom}}
td{{padding:9px 10px;border-bottom:1px solid var(--line);vertical-align:middle}}td:first-child,th:first-child{{padding-left:0;white-space:nowrap}}
.num{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}}td small{{color:var(--ink2)}}
.sw{{display:inline-block;width:10px;height:10px;border-radius:3px;background:var(--c);margin-right:8px;vertical-align:-1px}}
.vcol{{font-size:15px}}.barcell{{width:150px;padding-right:0}}
.vbar{{position:relative;display:block;height:14px}}.vb{{position:absolute;top:0;height:14px;border-radius:3px}}.vb.pos{{background:var(--pos)}}.vb.neg{{background:var(--neg)}}
.vmid{{position:absolute;left:50%;top:-3px;bottom:-3px;width:1px;background:var(--axis)}}
.scroll{{overflow-x:auto}}
.grid-svg{{width:100%;height:auto;display:block}}.glabel{{fill:var(--ink2);font-size:12px}}
.cell{{fill:var(--none)}}.lik-hi{{fill:var(--lik-hi);background:var(--lik-hi)}}.lik-mid{{fill:var(--lik-mid);background:var(--lik-mid)}}.lik-lo{{fill:var(--lik-lo);background:var(--lik-lo)}}
.o-good{{fill:var(--good);background:var(--good)}}.o-warn{{fill:var(--warn);background:var(--warn)}}.o-serious{{fill:var(--serious);background:var(--serious)}}
.o-crit{{fill:var(--crit);background:var(--crit)}}.o-none{{fill:var(--none);background:var(--none)}}.o-moved{{fill:var(--axis);background:var(--axis)}}
.hit2:hover{{stroke:var(--ink);stroke-width:1.5}}
.gkey{{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:12px;color:var(--ink2);margin-top:10px}}.gkey .sep{{flex-basis:100%;height:0}}
.key{{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px;vertical-align:-1px}}
.surp{{list-style:none;padding:0;margin:0}}.surp li{{display:grid;grid-template-columns:84px minmax(0,1fr);gap:14px;padding:12px 0;border-top:1px solid var(--line)}}
.surp p{{margin:4px 0 0;font-size:14px}}.m-when{{color:var(--ink2);font-size:13px;font-weight:600}}
@media (max-width:520px){{.surp li{{grid-template-columns:1fr;gap:2px}}}}
.trust{{list-style:none;padding:0;margin:8px 0 0;display:grid;gap:8px}}.trust li{{display:grid;grid-template-columns:22px auto minmax(0,1fr);gap:8px;align-items:baseline}}
.trust .muted{{font-size:13px}}.mark{{font-weight:700}}.ok .mark{{color:var(--pos)}}.bad .mark{{color:var(--neg)}}
.verdict{{font-weight:600}}
svg{{overflow:visible}}.grid{{stroke:var(--line)}}.axis{{stroke:var(--axis)}}.tick{{fill:var(--ink2);font-size:11px;font-variant-numeric:tabular-nums}}
.ln{{fill:none;stroke:var(--c);stroke-width:2;stroke-linejoin:round;stroke-linecap:round}}.end{{fill:var(--c);font-size:12px;font-weight:650}}
.hit{{fill:transparent}}.xhair{{stroke:var(--axis);opacity:0}}
.small{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px;margin-top:20px}}@media (max-width:640px){{.small{{grid-template-columns:1fr}}}}
figure{{margin:0;min-width:0}}figcaption{{font-size:13px;font-weight:600;margin-bottom:4px}}
.legend{{display:flex;gap:14px;font-size:13px;color:var(--ink2);margin-bottom:6px}}
#tt{{position:fixed;pointer-events:none;background:var(--paper);color:var(--ink);box-shadow:0 0 0 1px var(--line),0 6px 18px rgba(0,0,0,.12);border-radius:8px;padding:8px 10px;font-size:12px;display:none;z-index:9;max-width:300px}}
#tt div{{display:flex;align-items:center;gap:6px}}#tt b{{margin-left:auto;padding-left:12px;font-variant-numeric:tabular-nums}}.tt-h{{font-weight:650}}#tt .sw{{width:8px;height:8px;margin:0}}
details{{border-top:1px solid var(--line);padding:14px 0}}summary{{cursor:pointer;font-weight:600}}
.tl td{{min-width:150px;font-size:13px}}.tl td:first-child,.tl td:nth-child(2){{min-width:0}}
footer{{margin-top:40px;color:var(--ink2);font-size:12px}}
</style></head><body><main>
<header><h1>Run {run_id}</h1><p class="meta">{meta}</p></header>

<p class="head">{head}</p>
<div class="scroll"><table><thead><tr><th>Firm</th><th>Spent mostly on</th><th class="num">Spent, M</th><th class="num">Earnings per month, M</th><th class="num">Market share</th><th class="num">Value vs standing still, M</th><th></th></tr></thead><tbody>{vrows}</tbody></table></div>
<p class="note">Value vs standing still = profit earned during the run plus the business each firm now owns (its latest monthly earnings, kept up forever and discounted at {disc}% a year), minus what the firm was worth at month 1 if it had changed nothing. The game has no fixed end, so this is what the firms play for.</p>

{human}<section><h2>Month by month</h2><p class="muted">Top row: how likely the scenario drawn that month was. One row per firm: how its move turned out. Hover a square for the detail.</p>
{grid}<div class="gkey">{gkey}</div></section>

{expected}

<section><h2>Biggest surprises</h2><ul class="surp">{surprises}</ul></section>

<section><h2>Can we trust this run?</h2><p class="verdict">{trust_head}</p><ul class="trust">{trust}</ul></section>

<section>
<details><summary>How earnings, share, price and cash moved</summary><div class="legend">{legend}</div>{c_earn}<div class="small">{small}</div></details>
<details><summary>Every month in words</summary><div class="scroll"><table class="tl"><thead><tr><th class="num">Month</th><th>Drawn scenario</th>{th_firms}</tr></thead><tbody>{timeline}</tbody></table></div></details>
</section>
<footer>Generated from the run's export folder, exported {exported} UTC. Money in EUR million; one round is one month.</footer>
</main><div id="tt"></div>
<script>
(function(){{var tt=document.getElementById('tt');function show(e,html){{tt.innerHTML=html;tt.style.display='block';var x=e.clientX+14;if(x+tt.offsetWidth>innerWidth-8)x=e.clientX-tt.offsetWidth-14;tt.style.left=x+'px';tt.style.top=(e.clientY+14)+'px'}}
document.querySelectorAll('.hit2').forEach(function(c){{c.addEventListener('mousemove',function(e){{show(e,c.getAttribute('data-tip'))}});c.addEventListener('mouseleave',function(){{tt.style.display='none'}})}});
document.querySelectorAll('svg').forEach(function(svg){{var xh=svg.querySelector('.xhair');svg.querySelectorAll('.hit').forEach(function(h){{h.addEventListener('mousemove',function(e){{show(e,h.getAttribute('data-tip'));
if(xh){{xh.setAttribute('x1',h.dataset.x);xh.setAttribute('x2',h.dataset.x);xh.style.opacity=1}}}});h.addEventListener('mouseleave',function(){{tt.style.display='none';if(xh)xh.style.opacity=0}})}})}})}})();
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
