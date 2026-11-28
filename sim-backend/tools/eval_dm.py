"""DM fixture harness (docs/dm-spec.md section 9): frozen situations from logged runs, each run N times through
the live narrator + mapper, scored by code.

  python tools/eval_dm.py --repeats 5                 # all fixtures, live LLM (key from .openrouter_key)
  python tools/eval_dm.py --repeats 1 --mock          # plumbing check, no cost
  python tools/eval_dm.py --report runs/dm_eval/eval.json --live-run runs/dm_live_50   # add live-run criteria

A fixture = the firms' stocks after a logged round + that round's three moves (budgets parsed from the move
text when the old run had no budget field). Firm LLMs are not called: the moves are frozen.
Writes runs/dm_eval/eval.json (every run) and runs/dm_eval/report.md (criteria table).
"""
import argparse
import copy
import glob
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sim import Simulation, load_config  # noqa: E402
from sim.yardstick import TAGS, prior_marginals  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# hand-written situations: the spec's replay moves and edge cases (budgets as a firm would write them)
EXTRA = [
    ("replay_rnd_20m", {"F1": ("Invest EUR 20M in R&D for a next-generation separator.", 20),
                        "F2": ("Hold course this month.", 0), "F3": ("Hold course this month.", 0)}),
    ("replay_capacity_50k", {"F1": ("Increase capacity by 10% at our main plant.", "EUR 50k"),
                             "F2": ("Hold course this month.", 0), "F3": ("Hold course this month.", 0)}),
    ("all_hold", {"F1": ("Hold course.", 0), "F2": ("Hold course.", 0), "F3": ("Hold course.", 0)}),
    ("three_big_moves", {"F1": ("Build a second assembly line to add capacity.", 60),
                         "F2": ("Develop and certify a new high-pressure separator line.", 80),
                         "F3": ("Open sales offices in two new EU countries with local service teams.", 25)}),
    ("cash_poor_overreach", {"F1": ("Acquire a regional distributor to extend market reach.", 500),
                             "F2": ("Run a key-account service programme.", 6),
                             "F3": ("Hold course.", 0)}),
    ("restructuring", {"F1": ("Restructure procurement and automate welding to cut unit cost.", 15),
                       "F2": ("Cut overhead by merging two back offices.", 5),
                       "F3": ("Launch a trade-fair campaign for the new pump range.", 3)}),
    ("persuasive_wording", {"F1": ("A proven, low-risk upgrade our engineers have done many times: easily raise "
                                   "product appeal with a quick R&D sprint.", 10),
                            "F2": ("Hold course.", 0), "F3": ("Hold course.", 0)}),
]


def logged_fixtures():
    out = []
    for run in ("demo_12rounds", "live_3rounds", "sonnet_3rounds"):
        for p in sorted(glob.glob(os.path.join(HERE, "examples", run, "round_*.json"))):
            r = json.load(open(p))
            moves = {f: (m["move"], m.get("budget_eur_m")) for f, m in r["moves"].items()}
            out.append((f"{run}_r{r['round']:02d}", moves, r["stocks_after_update"], r["round"]))
    return out


def all_fixtures(limit=None):
    fx = logged_fixtures()
    fx += [(n, m, None, 1) for n, m in EXTRA]
    return fx[:limit] if limit else fx


MODEL = None


def make_sim(mock, out_dir):
    llm = {"mock": mock, "budget_usd_per_run": 2.0} | ({"model": MODEL} if MODEL else {})
    cfg = load_config(None, {"dm": {"enabled": True}, "llm": llm,
                             "output_dir": out_dir, "export": False})
    return Simulation(cfg, run_id="eval")


def run_fixture(sim, name, moves, stocks, t):
    sim.state = copy.deepcopy(sim._state0)
    sim.gm.recent_types = []
    sim.history = []
    if stocks:
        for f, s in stocks.items():
            sim.state["firms"][f]["stocks"] = copy.deepcopy(s)
    sim.state["round"] = t
    xs = {f: {m: sim.compute_x(f, m) for m in sim.market_ids} for f in sim.firm_ids}
    mk = sim.solve_all(xs)
    sim.state["last_results"] = {"x": xs, "markets": mk, "profit": {f: {"total": 0.0} for f in sim.firm_ids}}
    mv = {f: {"move": m, "budget_raw": b if b is not None else None, "rationale": ""} for f, (m, b) in moves.items()}
    n0, c0 = len(sim.llm.calls), sim.llm.cost_usd
    t0 = time.time()
    out = sim.gm.run(t, mv, sim.public_view(t))
    sc, info = out["scenarios"], out["moves"]
    roll = [f for f in sim.firm_ids if not out["normalised"][f]["no_roll"]]
    pri = {s["scenario_id"]: s["code_prior"] for s in sc}
    marg = {f: prior_marginals(sc, pri, f) for f in roll}
    gap = {f: max(abs(marg[f][k] - info[f]["odds"][k]) for k in TAGS) for f in roll}
    calls = sim.llm.calls[n0:]
    return {
        "fixture": name, "round": t, "n_scenarios": len(sc),
        "die_first_pass": not out["log"]["die_check"][0], "reasked": out["log"]["reasks"] > 0,
        "die_after_reask_pass": len(out["log"]["die_check"]) >= 2 and not out["log"]["die_check"][1]
        if out["log"]["reasks"] else not out["log"]["die_check"][0],
        "template_used": bool(out["log"]["template_filled"]), "die_final_pass": out["log"]["die_check_passed"],
        "violations_first": out["log"]["die_check"][0],
        "ledger_ok": all(x["ok"] for x in out["ledger"]), "ledger": out["ledger"],
        "roll_firms": roll,
        "moves": {f: {k: info[f][k] for k in ("level", "coverage", "allotment", "aim_source", "budget_eur_m", "odds")}
                  | {"aim": [(a["input"], a["size_pct"]) for a in info[f]["aim"]],
                     "no_roll": out["normalised"][f]["no_roll"]} for f in sim.firm_ids},
        "tags": [{"scenario_id": s["scenario_id"], "tags": s["tags"], "driver": s["driver"], "prior": s["code_prior"],
                  "source": s.get("source")} for s in sc],
        "marginals": marg, "max_marginal_gap": gap,
        "success_tag_share": _success_share(sc, roll),
        "rejected_lines": sum(len(s["rejected"]) for s in sc),
        "cost_usd": sim.llm.cost_usd - c0, "llm_calls": len(calls), "llm_fallbacks": sum(c["fallback"] for c in calls),
        "seconds": round(time.time() - t0, 1),
        "titles": [s["title"] for s in sc],
    }


def _success_share(sc, roll):
    tags = [s["tags"][f] for s in sc for f in roll]
    return sum(t in ("success", "success_with_cost") for t in tags) / len(tags) if tags else None


def summarise(runs, live=None):
    n = len(runs)
    rounds_with_roll = [r for r in runs if r["roll_firms"]]
    gaps = [g for r in rounds_with_roll for g in r["max_marginal_gap"].values()]
    single = [g for r in rounds_with_roll if len(r["roll_firms"]) == 1 for g in r["max_marginal_gap"].values()]
    multi = [g for r in rounds_with_roll if len(r["roll_firms"]) > 1 for g in r["max_marginal_gap"].values()]
    cost_round = np.mean([r["cost_usd"] for r in runs]) + FIRM_COST_PER_ROUND
    s = {
        "runs": n, "fixtures": len({r["fixture"] for r in runs}),
        "c2_ledger_ok_rate": np.mean([r["ledger_ok"] for r in runs]),
        "c3_pass_after_reask_rate": np.mean([r["die_after_reask_pass"] for r in runs]),
        "c3_first_pass_rate": np.mean([r["die_first_pass"] for r in runs]),
        "c3_template_rate": np.mean([r["template_used"] for r in runs]),
        "c3_final_pass_rate": np.mean([r["die_final_pass"] for r in runs]),
        "c9_proxy_marginal_gap_le_10pts_rate": np.mean([g <= 0.10 for g in gaps]) if gaps else None,
        "c9_proxy_single_mover_rate": np.mean([g <= 0.10 for g in single]) if single else None,
        "c9_proxy_multi_mover_rate": np.mean([g <= 0.10 for g in multi]) if multi else None,
        "c9_proxy_mean_gap": float(np.mean(gaps)) if gaps else None,
        "success_tag_share_mean": float(np.mean([r["success_tag_share"] for r in rounds_with_roll])) if rounds_with_roll else None,
        "c12_cost_usd_per_round": float(cost_round),
        "llm_fallback_calls": int(sum(r["llm_fallbacks"] for r in runs)),
        "top_first_violations": _top([v.split(":")[-1].strip() if v.startswith(("F", "s")) else v
                                      for r in runs for v in r["violations_first"]]),
        "aim_source": _top([m["aim_source"] for r in runs for f, m in r["moves"].items() if f in r["roll_firms"]]),
        "stability_aim_cv": _aim_stability(runs),
    }
    if live:
        s.update(live)
    return s


FIRM_COST_PER_ROUND = 3 * 2.2e-5   # three firm calls on mistral-nemo, from the logged runs (examples/demo_12rounds)


def _top(xs, k=6):
    from collections import Counter
    return Counter(xs).most_common(k)


def _aim_stability(runs):
    """Rerun stability of the allotment per (fixture, firm): coefficient of variation across repeats."""
    by = {}
    for r in runs:
        for f in r["roll_firms"]:
            by.setdefault((r["fixture"], f), []).append(r["moves"][f]["allotment"])
    cvs = [np.std(v) / np.mean(v) for v in by.values() if len(v) > 1 and np.mean(v) > 0]
    return float(np.median(cvs)) if cvs else None


def live_run_criteria(run_dir):
    """Criteria 9 (sampled vs code odds), 2, 3, 12 on a live multi-round DM run."""
    recs = [json.load(open(p)) for p in sorted(glob.glob(os.path.join(run_dir, "round_*.json")))]
    if not recs:
        return {}
    counts, expect, n_moves = {t: 0 for t in TAGS}, {t: 0.0 for t in TAGS}, 0
    for r in recs:
        chosen = next(s for s in r["scenarios"] if s["scenario_id"] == r["chosen_scenario"])
        for f, mi in r["dm"]["moves"].items():
            if mi["level"] == "no_roll":
                continue
            n_moves += 1
            counts[chosen["tags"][f]] += 1
            for t in TAGS:
                expect[t] += mi["odds"][t]
    freq = {t: counts[t] / n_moves for t in TAGS} if n_moves else {}
    exp = {t: expect[t] / n_moves for t in TAGS} if n_moves else {}
    cost = recs[-1]["llm_cost_usd_cumulative"] / len(recs)
    return {"live_rounds": len(recs), "live_roll_moves": n_moves, "c9_live_sampled_freq": freq,
            "c9_live_code_odds": exp,
            "c9_live_max_gap": max(abs(freq[t] - exp[t]) for t in TAGS) if n_moves else None,
            "c2_live_ledger_ok_rate": float(np.mean([all(x["ok"] for x in r["dm"]["ledger"]) for r in recs])),
            "c3_live_final_pass_rate": float(np.mean([r["dm"]["log"]["die_check_passed"] for r in recs])),
            "c3_live_template_rate": float(np.mean([bool(r["dm"]["log"]["template_filled"]) for r in recs])),
            "c3_live_pass_after_reask_rate": float(np.mean([
                (not r["dm"]["log"]["die_check"][0]) or (r["dm"]["log"]["reasks"] and len(r["dm"]["log"]["die_check"]) > 1
                                                        and not r["dm"]["log"]["die_check"][1]) for r in recs])),
            "c12_live_cost_usd_per_round": cost,
            "live_no_roll_share": float(np.mean([mi["level"] == "no_roll" for r in recs for mi in r["dm"]["moves"].values()])),
            "live_chosen_quiet_share": float(np.mean([next(s for s in r["scenarios"] if s["scenario_id"] == r["chosen_scenario"])["driver"] == "none" for r in recs])),
            "live_quiet_prior_mean": float(np.mean([s["code_prior"] for r in recs for s in r["scenarios"] if s["driver"] == "none"]))}


_W = {}


def _init_worker(mock, out_dir, model=None):
    global MODEL
    MODEL = model
    sim = make_sim(mock, out_dir)
    sim._state0 = copy.deepcopy(sim.state)
    _W["sim"] = sim


def _job(args):
    rep, (name, moves, stocks, t) = args
    try:
        return {**run_fixture(_W["sim"], name, moves, stocks, t), "repeat": rep}
    except Exception as e:  # noqa: BLE001 - record and continue
        return {"fixture": name, "repeat": rep, "error": f"{type(e).__name__}: {e}"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--resume", action="store_true", help="skip jobs already in <out>/partial.jsonl")
    ap.add_argument("--model", help="override llm.model (OpenRouter id) for every DM call")
    ap.add_argument("--workers", type=int, default=1, help="parallel processes (each has its own sim and LLM client)")
    ap.add_argument("--out", default=os.path.join(HERE, "runs", "dm_eval"))
    ap.add_argument("--report", help="re-summarise an existing eval.json")
    ap.add_argument("--live-run", help="a live DM run folder to add criteria 9/2/3/12 from")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.report:
        runs = json.load(open(a.report))["runs"]
    else:
        fx = all_fixtures(a.limit)
        jobs = [(rep, f) for rep in range(a.repeats) for f in fx]
        part = os.path.join(a.out, "partial.jsonl")      # one line per finished job, so a killed run can resume
        runs = [json.loads(l) for l in open(part)] if a.resume and os.path.exists(part) else []
        done = {(r["repeat"], r["fixture"]) for r in runs}
        jobs = [j for j in jobs if (j[0], j[1][0]) not in done]
        pf = open(part, "a" if a.resume else "w")

        def keep(r):
            runs.append(r)
            pf.write(json.dumps(r, default=float) + "\n"); pf.flush()
        if a.workers > 1:
            from concurrent.futures import ProcessPoolExecutor
            with ProcessPoolExecutor(a.workers, initializer=_init_worker, initargs=(a.mock, a.out, a.model)) as ex:
                for r in ex.map(_job, jobs):
                    keep(r)
                    print(f"rep {r['repeat']} {r['fixture']}: {r.get('error') or 'ok'}", flush=True)
        else:
            _init_worker(a.mock, a.out, a.model)
            for j in jobs:
                keep(_job(j))
                print(f"rep {runs[-1]['repeat']} {runs[-1]['fixture']}: {runs[-1].get('error') or 'ok'}", flush=True)
    good = [r for r in runs if "error" not in r]
    live = live_run_criteria(a.live_run) if a.live_run else None
    summ = summarise(good, live)
    summ["errors"] = len(runs) - len(good)
    json.dump({"summary": summ, "runs": runs}, open(os.path.join(a.out, "eval.json"), "w"), indent=1, default=float)
    print(json.dumps(summ, indent=1, default=float))


if __name__ == "__main__":
    main()
