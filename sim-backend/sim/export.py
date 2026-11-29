"""Demo output protocol: turns a run folder's raw round files into tidy, versioned files for visualisation.

Layout written to <run_dir>/export/ (see docs/output-protocol.md):
  manifest.json        what the run is, units, entities, file list, status
  timeseries.csv/.json one row per round x firm x market: prices, quantities, shares, profit, x inputs, stocks, NPV
  markets.csv/.json    one row per round x market: market size, outside share, exogenous variables
  decisions.json       firm moves grouped by firm, then by round; decisions.csv the same, flat
  scenarios.json       per round: every scenario with narrative, effects, probability, chosen flag, impact preview
  scenarios.csv        flat, one row per round x scenario
  rounds.json          per round timeline: moves, chosen scenario, probabilities, applied effects, warnings, cost
  effects_applied.csv  every effect that actually changed the simulation, one row each
  llm_calls.json       every LLM call with role, prompts, raw reply, tokens, cost
  config.json          the run configuration (API key redacted)

Everything is rebuilt from round_NNN.json and llm_calls_round_NNN.json, so it works for old runs too:
  python tools/export_run.py runs/<run_id>
"""
import csv
import glob
import json
import os
import re
from datetime import datetime, timezone

PROTOCOL = "supergut-sim-output"
PROTOCOL_VERSION = "1.0"

UNITS = {
    "money": "EUR million per month (stocks such as cash: EUR million)",
    "price": "index; 1.0 = start-state unit cost, so price/marginal_cost is the markup",
    "quantity": "index units per month (revenue = price x quantity, EUR million)",
    "share": "fraction of the market including the outside option (0-1)",
    "capacity": "index units per month (same unit as quantity)",
    "knowledge": "R&D knowledge stock, EUR million of accumulated effective R&D",
    "customer_base": "installed-base index (drives service income and loyalty)",
    "utilisation": "quantity / capacity",
    "round": "one month; round 1 is the first simulated month",
    "probability": "decision model probability of a scenario (0-1, sums to 1 per round)",
    "delta_npv_horizon": "EUR million, change in discounted profit over the preview horizon vs no scenario",
}

FIRM_STOCK_FIELDS = ("knowledge", "cash")


def _load(path):
    with open(path) as fh:
        return json.load(fh)


def _round_files(run_dir):
    pat = re.compile(r"round_(\d{3})\.json$")
    files = [(int(pat.search(p).group(1)), p) for p in glob.glob(os.path.join(run_dir, "round_*.json"))
             if pat.search(p)]
    return [p for _, p in sorted(files)]


def _write_csv(path, rows):
    cols = []
    for r in rows:
        for k in r:
            if k not in cols:
                cols.append(k)
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: _cell(r.get(k)) for k in cols})


def _cell(v):
    if isinstance(v, float):
        return round(v, 8)
    if isinstance(v, (dict, list)):
        return json.dumps(v, default=float)
    return v


def _write_json(path, obj):
    with open(path, "w") as fh:
        json.dump(obj, fh, indent=1, default=float)


def _sum_pipeline(pipe, market=None):
    """Total still in an investment pipeline (not yet arrived): capacity units, or knowledge EUR million."""
    tot = 0.0
    for item in pipe or []:
        if market is not None and item.get("market", market) != market:
            continue
        tot += float(item.get("units", item.get("amount", 0.0)) or 0.0)
    return tot


def _short_preview(preview):
    return {f: {"delta_npv_horizon": p.get("delta_npv_horizon"),
                "delta_profit_from_x": p.get("delta_profit_from_x"),
                "one_off_money": p.get("one_off_money"),
                "horizon_months": p.get("horizon_months")}
            for f, p in (preview or {}).items()}


def export_run(run_dir, status="complete", out_name="export"):
    """Build the export folder for one run. Returns the manifest dict."""
    out = os.path.join(run_dir, out_name)
    os.makedirs(out, exist_ok=True)
    recs = [_load(p) for p in _round_files(run_dir)]
    cfg_path = os.path.join(run_dir, "config.json")
    cfg = _load(cfg_path) if os.path.exists(cfg_path) else {}
    if cfg.get("llm", {}).get("api_key"):
        cfg["llm"]["api_key"] = "<redacted>"
    summary_path = os.path.join(run_dir, "summary.json")
    summary = _load(summary_path) if os.path.exists(summary_path) else {}
    cal_path = os.path.join(run_dir, "calibration.json")
    cal = summary.get("calibration") or (_load(cal_path) if os.path.exists(cal_path) else None)

    iv_path = os.path.join(run_dir, "control", "interventions.json")
    ivs = _load(iv_path).get("handled", []) if os.path.exists(iv_path) else None   # None = controls never used
    ivs_by_round = {}
    for x in ivs or []:
        if x.get("status") == "applied":
            ivs_by_round.setdefault(x.get("applied_round"), []).append(x)

    firms = list(recs[0]["profit"].keys()) if recs else []
    markets = list(recs[0]["markets"].keys()) if recs else []
    run_id = recs[0]["run_id"] if recs else os.path.basename(run_dir.rstrip("/"))

    ts, mrows, dec_flat, scen_flat, eff_rows, rounds = [], [], [], [], [], []
    decisions = {f: [] for f in firms}
    scen_json = []
    npv = {f: 0.0 for f in firms}
    prev_exo = None

    for r in recs:
        t = r["round"]
        probs = r.get("probabilities") or {}
        chosen = r.get("chosen_scenario")
        for f in firms:
            npv[f] += r["profit"][f].get("discounted", 0.0)

        # investment spend booked this round by the chosen scenario (EUR million, paid next round)
        inv = {}
        for e in (r.get("applied") or {}).get("effects", []):
            if str(e.get("target", "")).startswith("invest_") and e.get("firm_id"):
                k = (e["firm_id"], e["target"])
                inv[k] = inv.get(k, 0.0) + float(e.get("spend_after_cash_gate", e.get("value")) or 0.0)

        # ---- timeseries: round x firm x market
        for i, f in enumerate(firms):
            pr = r["profit"][f]
            st = r["stocks_after_update"][f]
            for m in markets:
                mk = r["markets"][m]
                x = r["x"][f][m]
                row = {"round": t, "firm_id": f, "market_id": m,
                       "price": mk["prices"][i], "quantity": mk["quantities"][i], "share": mk["shares"][i],
                       "revenue": mk["revenue"][i], "variable_cost": mk["variable_cost"][i],
                       "gross_profit_market": mk["gross_profit"][i], "utilisation": mk["utilisation"][i],
                       "effective_unit_cost": (mk.get("effective_unit_cost") or [None] * len(firms))[i],
                       "markup": mk["prices"][i] / x["marginal_cost"] if x.get("marginal_cost") else None}
                row.update({f"x_{k}": v for k, v in x.items()})
                row.update({"profit_gross": pr["gross_profit"], "profit_fixed_cost": pr["fixed_cost"],
                            "profit_wildcard": pr["wildcard"],
                            "profit_other_income": pr.get("other_income"),
                            "wildcard_service_income": pr.get("wildcard_parts", {}).get("service_income"),
                            "wildcard_interest": pr.get("wildcard_parts", {}).get("interest"),
                            "wildcard_one_offs": sum(o.get("amount", 0.0) if isinstance(o, dict) else float(o)
                                                     for o in pr.get("wildcard_parts", {}).get("one_offs", [])),
                            "profit_total": pr["total"], "profit_discounted": pr["discounted"],
                            "npv_cumulative": npv[f],
                            "stock_capacity": (st.get("capacity") or {}).get(m),
                            "stock_capacity_pipeline": _sum_pipeline(st.get("capacity_pipeline"), m),
                            "stock_knowledge": st.get("knowledge"),
                            "stock_knowledge_pipeline": _sum_pipeline(st.get("knowledge_pipeline")),
                            "stock_customer_base": (st.get("customer_base") or {}).get(m),
                            "stock_cash": st.get("cash"),
                            "invest_capacity_applied": inv.get((f, "invest_capacity"), 0.0),
                            "invest_knowledge_applied": inv.get((f, "invest_knowledge"), 0.0),
                            "chosen_scenario": chosen})
                ts.append(row)

        # ---- markets: round x market
        exo = r.get("exogenous_next", {})
        for m in markets:
            mk = r["markets"][m]
            # conditions during this round: recorded directly by newer runs; older runs only have the post-round copy
            e = (r.get("exogenous") or prev_exo or exo).get(m, {})
            row = {"round": t, "market_id": m, "market_name": e.get("name"),
                   "expenditure": e.get("expenditure"), "outside_share": mk.get("outside_share"),
                   "growth_pct_yr": e.get("growth_pct_yr"), "input_cost_index": e.get("input_cost_index"),
                   "fx_usd_per_eur": e.get("fx_usd_per_eur"), "interest_rate_pct_yr": e.get("interest_rate_pct_yr"),
                   "avg_price": sum(p * s for p, s in zip(mk["prices"], mk["shares"])) / max(sum(mk["shares"]), 1e-12),
                   "total_revenue": sum(mk["revenue"]), "solver_converged": mk.get("solver", {}).get("converged")}
            for f in firms:
                row[f"tariff_pct_{f}"] = (e.get("tariff_pct") or {}).get(f)
            mrows.append(row)
        prev_exo = exo

        # ---- decisions
        for f in firms:
            mv = dict(r["moves"][f])
            src = mv.pop("source", None) or "llm"
            d = {"round": t, **mv, "move_source": src}
            dmi = ((r.get("dm") or {}).get("moves") or {}).get(f)
            if dmi:   # DM runs only (additive fields): code-set level, coverage, odds and the outcome drawn
                ch_sc = next((s for s in r.get("scenarios", []) if s["scenario_id"] == r.get("chosen_scenario")), {})
                d.update({"dm_level": dmi.get("level"), "dm_coverage": dmi.get("coverage"),
                          "dm_allotment_eur_m": dmi.get("allotment"), "dm_aim": dmi.get("aim"),
                          **{f"dm_odds_{k}": v for k, v in (dmi.get("odds") or {}).items()},
                          "dm_outcome": (ch_sc.get("tags") or {}).get(f) if not mv.get("no_roll") else None})
            decisions[f].append(d)
            dec_flat.append({"firm_id": f, **d})

        # ---- scenarios
        rs = []
        for s in r.get("scenarios", []):
            sid = s["scenario_id"]
            item = {k: v for k, v in s.items() if k not in ("impact_preview",)}
            item["probability"] = probs.get(sid)
            item["chosen"] = (sid == chosen) if chosen is not None else None
            item["impact_preview"] = _short_preview(s.get("impact_preview"))
            rs.append(item)
            flat = {"round": t, "scenario_id": sid, "title": s.get("title"), "driver": s.get("driver"),
                    "probability": probs.get(sid), "chosen": item["chosen"],
                    "n_effects": len(s.get("effects", [])), "n_rejected": len(s.get("rejected", [])),
                    "narrative": s.get("narrative")}
            for f, p in item["impact_preview"].items():
                flat[f"delta_npv_{f}"] = p.get("delta_npv_horizon")
            scen_flat.append(flat)
        scen_json.append({"round": t, "chosen_scenario": chosen, "scenarios": rs})

        # ---- applied effects
        applied = (r.get("applied") or {}).get("effects", [])
        for e in applied:
            eff_rows.append({"round": t, "scenario_id": chosen, **e})

        # ---- round timeline
        resp = r.get("decision_response") or {}
        calls = r.get("llm_calls", [])
        ch = next((s for s in r.get("scenarios", []) if s["scenario_id"] == chosen), None)
        rounds.append({
            "round": t,
            "moves": {f: r["moves"][f].get("move") for f in firms},
            "move_sources": {f: r["moves"][f].get("source") or "llm" for f in firms},
            "scenario_ids": [s["scenario_id"] for s in r.get("scenarios", [])],
            "probabilities": probs,
            "chosen_scenario": chosen,
            "chosen_title": ch.get("title") if ch else None,
            "chosen_narrative": ch.get("narrative") if ch else None,
            "apply_mode": cfg.get("strategy", {}).get("apply_mode"),
            "decision_model_id": resp.get("model_id"),
            "decision_model_fallback_used": bool(resp.get("fallback_used")),
            "probability_warning": r.get("probability_warning"),
            "applied_effects": applied,
            "x_override": (r.get("applied") or {}).get("x_override"),
            "critic_violations": r.get("critic_violations"),
            "profit_total": {f: r["profit"][f]["total"] for f in firms},
            "npv_cumulative": dict(npv),
            "llm_calls": len(calls),
            "llm_fallbacks": sum(1 for c in calls if c.get("fallback")),
            "llm_cost_usd_cumulative": r.get("llm_cost_usd_cumulative"),
        })
        if ivs is not None:   # human controls used (additive): one line per applied intervention
            rounds[-1]["interventions"] = [_iv_line(x) for x in ivs_by_round.get(t, [])]
        if r.get("dm"):   # DM runs only (additive): the code checks of this round
            lg = r["dm"].get("log") or {}
            rounds[-1].update({"dm_ledger_ok": all(x.get("ok") for x in r["dm"].get("ledger") or []),
                               "dm_die_check_first_pass": not (lg.get("die_check") or [[]])[0],
                               "dm_die_check_passed": lg.get("die_check_passed"),
                               "dm_template_filled": lg.get("template_filled") or []})

    # ---- LLM calls with full prompts
    llm = []
    for p in sorted(glob.glob(os.path.join(run_dir, "llm_calls_round_*.json"))):
        t = int(re.search(r"(\d{3})\.json$", p).group(1))
        for c in _load(p):
            llm.append({"round": t, **c})

    _write_csv(os.path.join(out, "timeseries.csv"), ts)
    _write_json(os.path.join(out, "timeseries.json"), ts)
    _write_csv(os.path.join(out, "markets.csv"), mrows)
    _write_json(os.path.join(out, "markets.json"), mrows)
    _write_json(os.path.join(out, "decisions.json"), decisions)
    _write_csv(os.path.join(out, "decisions.csv"), dec_flat)
    _write_json(os.path.join(out, "scenarios.json"), scen_json)
    _write_csv(os.path.join(out, "scenarios.csv"), scen_flat)
    _write_json(os.path.join(out, "rounds.json"), rounds)
    _write_csv(os.path.join(out, "effects_applied.csv"), eff_rows or [{"round": None, "scenario_id": None}])
    _write_json(os.path.join(out, "llm_calls.json"), llm)
    _write_json(os.path.join(out, "config.json"), cfg)
    if ivs is not None:
        _write_json(os.path.join(out, "interventions.json"), ivs)
        _write_csv(os.path.join(out, "interventions.csv"), [{
            "applied_round": x.get("applied_round"), "applied_at": x.get("applied_at"), "id": x.get("id"),
            "kind": x.get("kind"), "firm_id": x.get("firm_id"), "market_id": x.get("market_id"),
            "target": x.get("target"), "op": x.get("op"), "value": x.get("value"),
            "move": x.get("move"), "budget_eur_m": x.get("budget_eur_m"), "headline": x.get("headline"),
            "before": x.get("before"), "after": x.get("after"), "origin": x.get("origin"),
            "status": x.get("status"), "reason": x.get("reason"), "line": _iv_line(x)} for x in ivs]
            or [{"applied_round": None, "id": None}])

    # ---- DM dynamics (additive; only when present): outside events, ratings, precedent book, parameters
    ev_rows, rate_rows = [], []
    for r in recs:
        ev = r.get("events")
        if ev:
            ev_rows.append({"round": r["round"], "fired": ev.get("fired", []), "state": ev.get("state"),
                            "draws": ev.get("log", [])})
        for f, mi in ((r.get("dm") or {}).get("moves") or {}).items():
            rt = mi.get("rating")
            if rt:
                rate_rows.append({"round": r["round"], "firm_id": f, "label": rt.get("label"), "level": rt["level"],
                                  "rater": rt.get("rater", "llm"), "rater_note": rt.get("rater_note"),
                                  "dc_expected": rt.get("dc_expected"),
                                  "m_llm": rt["multiplier"], "m_final": rt["m_final"], "decision": rt["audit"]["decision"],
                                  "precedent_id": rt.get("precedent_id"), "feature": rt.get("feature"),
                                  "reason": rt.get("reason"), "pid": rt.get("pid"),
                                  "precedents_shown": rt.get("precedents_shown"), "audit": rt["audit"],
                                  "blind_recheck": rt.get("blind_recheck"), "coverage": mi.get("coverage"),
                                  "odds": mi.get("odds")})
    dyn_files = {}
    if ev_rows:
        _write_json(os.path.join(out, "events.json"), ev_rows)
        dyn_files["events.json"] = "per round: outside events fired from the pool, regime state, every hazard draw (p, uniform, covariates)"
    if rate_rows:
        _write_json(os.path.join(out, "ratings.json"), rate_rows)
        dyn_files["ratings.json"] = "per round x firm: who rated (decision_model or llm), rater level, menu multiplier, bounded final multiplier, precedent decision and audit"
    for name, desc in (("precedents.json", "the precedent book at the end of the run (constitutional anchors + rulings)"),
                       ("parameters_used.json", "every DM-dynamics parameter the run read, with its label and source")):
        src = os.path.join(run_dir, name)
        if os.path.exists(src):
            _write_json(os.path.join(out, name), _load(src))
            dyn_files[name] = desc

    files = {
        "timeseries.csv": "one row per round x firm x market: price, quantity, share, profit parts, x inputs, stocks, cumulative NPV",
        "timeseries.json": "same rows as timeseries.csv, as a JSON array",
        "markets.csv": "one row per round x market: market size, outside share, exogenous variables, average price",
        "markets.json": "same rows as markets.csv, as a JSON array",
        "decisions.json": "firm moves grouped by firm id, then a list ordered by round",
        "decisions.csv": "firm moves, one row per round x firm",
        "scenarios.json": "per round: all scenarios with narrative, effects, rejected effects, probability, chosen flag, impact preview",
        "scenarios.csv": "one row per round x scenario: title, probability, chosen, effect counts, NPV preview per firm",
        "rounds.json": "per round timeline: moves, probabilities, chosen scenario, applied effects, warnings, LLM cost",
        "effects_applied.csv": "every effect applied to the simulation, one row each",
        "report.html": "human-readable run report (sim/report.py): verdict, charts, turning points, health checks",
        "llm_calls.json": "every LLM call with full system/user prompts, raw reply, parsed output, tokens, cost",
        **({"interventions.json": "human controls: every move and shock record, applied, rejected or cancelled (docs/control-protocol.md)",
            "interventions.csv": "same, one row per record, with a readable line"} if ivs is not None else {}),
        "config.json": "run configuration (API key redacted)",
        **dyn_files,
    }
    manifest = {
        "protocol": PROTOCOL,
        "protocol_version": PROTOCOL_VERSION,
        "run_id": run_id,
        "status": status,
        "exported_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "rounds_completed": len(recs),
        "rounds_planned": cfg.get("rounds"),
        "round_length": "month",
        "firms": firms,
        "markets": markets,
        "market_names": {m: (recs[0].get("exogenous_next", {}).get(m, {}).get("name") if recs else None) for m in markets},
        "apply_mode": cfg.get("strategy", {}).get("apply_mode"),
        "decision_model": cfg.get("strategy", {}).get("decision_model"),
        "decision_model_enabled": cfg.get("strategy", {}).get("decision_model_enabled", True),
        "llm_model": None if cfg.get("llm", {}).get("mock") else cfg.get("llm", {}).get("model"),
        "llm_mock": bool(cfg.get("llm", {}).get("mock")),
        "llm_cost_usd": recs[-1].get("llm_cost_usd_cumulative") if recs else 0.0,
        "final_npv": dict(npv),
        "controls_used": bool(ivs),
        **({"interventions": {"moves": sum(1 for x in ivs if x.get("kind") == "move" and x.get("status") == "applied"),
                              "shocks": sum(1 for x in ivs if x.get("kind") == "shock" and x.get("status") == "applied"),
                              "rejected": sum(1 for x in ivs if x.get("status") == "rejected")}} if ivs is not None else {}),
        "calibration": {k: cal.get(k) for k in ("sigma", "p0", "q0", "K0", "E0")} if cal else None,
        "units": UNITS,
        "files": files,
        "timing_note": ("Round t: prices and profits use x at the start of t; stocks are after round t's profit and "
                        "investment arrivals; the chosen scenario's effects are applied at the end of t and first "
                        "show in round t+1."),
    }
    _write_json(os.path.join(out, "manifest.json"), manifest)
    _update_index(os.path.dirname(os.path.abspath(run_dir.rstrip("/"))), manifest, os.path.basename(run_dir.rstrip("/")))
    return manifest


def _iv_line(x):
    """One readable line for the story timeline."""
    k = x.get("kind")
    if k == "move":
        return f"Human set {x.get('firm_id')}'s move: {x.get('move')} (EUR {x.get('budget_eur_m', 0):g}M)"
    if k == "shock_end":
        return f"Temporary shock {x.get('id', '').replace(':end', '')} ended: {x.get('target')} back for {x.get('firm_id') or 'market'}"
    def fmt(d):
        vals = [(m, v) for m, v in (d or {}).items() if isinstance(v, (int, float))]
        return ", ".join(f"{v:.4g}" if len(vals) == 1 else f"{m} {v:.4g}" for m, v in vals)
    who = f" for {x.get('firm_id')}" if x.get("firm_id") else ""
    dur = f" for {x['duration_rounds']} rounds" if x.get("duration_rounds") else ""
    head = f" ({x['headline']})" if x.get("headline") else ""
    return f"Shock: {x.get('target')}{who} {fmt(x.get('before'))} -> {fmt(x.get('after'))}{dur}{head}"


def _update_index(output_dir, manifest, folder):
    """runs/index.json: one entry per exported run, newest first, so a demo can list and pick runs."""
    path = os.path.join(output_dir, "index.json")
    try:
        idx = _load(path)
    except (OSError, ValueError):
        idx = {"protocol": PROTOCOL, "protocol_version": PROTOCOL_VERSION, "runs": []}
    idx["runs"] = [r for r in idx.get("runs", []) if r.get("folder") != folder]
    idx["runs"].insert(0, {"folder": folder, "run_id": manifest["run_id"], "status": manifest["status"],
                           "exported_at": manifest["exported_at"], "rounds_completed": manifest["rounds_completed"],
                           "firms": manifest["firms"], "llm_model": manifest["llm_model"],
                           "manifest": f"{folder}/export/manifest.json"})
    _write_json(path, idx)
