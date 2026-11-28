"""Human-label tooling for DM criteria 7 and 10 (spec section 9).

Criterion 7: weighted kappa between a rater's difficulty levels and the team's, on held-out reference moves,
and the team members' agreement with each other (the rater must be no worse).

  python tools/dm_label_tools.py kappa sim/data/reference_moves.csv            # team vs team, provisional vs team
  python tools/dm_label_tools.py kappa sim/data/reference_moves.csv --rater rater.csv   # rater.csv: id,level

Criterion 10: a list of scenario stories for Tuomas to label plausible / not plausible, so a judge can later be
validated against those labels.

  python tools/dm_label_tools.py stories runs/dm_live_50 --n 30 --out sim/data/plausibility_labels.csv
  python tools/dm_label_tools.py plaus sim/data/plausibility_labels.csv [--judge judge.csv]   # judge.csv: id,plausible

Ratings use the ordered scale no_roll < routine < standard < hard < very_hard < near_impossible.
Quadratic weights, as is usual for ordinal scales.
"""
import argparse
import csv
import glob
import json
import os
import random
import sys

import numpy as np

SCALE = ["no_roll", "routine", "standard", "hard", "very_hard", "near_impossible"]
IDX = {k: i for i, k in enumerate(SCALE)}
THRESHOLD = 0.6


def weighted_kappa(a, b, k=len(SCALE)):
    """Quadratic-weighted Cohen's kappa for two lists of ordinal indices."""
    if len(a) < 2:
        return None
    o = np.zeros((k, k))
    for x, y in zip(a, b):
        o[x, y] += 1
    o /= o.sum()
    e = np.outer(o.sum(1), o.sum(0))
    w = np.array([[(i - j) ** 2 for j in range(k)] for i in range(k)]) / (k - 1) ** 2
    de = (w * e).sum()
    return None if de == 0 else float(1 - (w * o).sum() / de)


def _pairs(rows, ca, cb):
    a, b = [], []
    for r in rows:
        x, y = (r.get(ca) or "").strip(), (r.get(cb) or "").strip()
        if x in IDX and y in IDX:
            a.append(IDX[x]); b.append(IDX[y])
    return a, b


def cmd_kappa(a):
    rows = list(csv.DictReader(open(a.csv)))
    if a.rater:
        rated = {r["id"]: r["level"] for r in csv.DictReader(open(a.rater))}
        for r in rows:
            r["rater"] = rated.get(r["id"], "")
    team = [c for c in rows[0] if c.startswith("team_level_")]
    out = {}
    for i, c1 in enumerate(team):
        for c2 in team[i + 1:]:
            x, y = _pairs(rows, c1, c2)
            out[f"{c1} vs {c2}"] = {"n": len(x), "kappa": weighted_kappa(x, y)}
    for src in (["rater"] if a.rater else []) + ["provisional_level"]:
        for c in team:
            x, y = _pairs(rows, src, c)
            out[f"{src} vs {c}"] = {"n": len(x), "kappa": weighted_kappa(x, y)}
    team_k = [v["kappa"] for k, v in out.items() if k.startswith("team_") and v["kappa"] is not None]
    if a.rater:
        rk = [v["kappa"] for k, v in out.items() if k.startswith("rater ") and v["kappa"] is not None]
        if rk:
            out["criterion_7"] = {"rater_kappa_mean": float(np.mean(rk)), "team_kappa_mean": float(np.mean(team_k)) if team_k else None,
                                  "pass": bool(np.mean(rk) >= THRESHOLD and (not team_k or np.mean(rk) >= np.mean(team_k)))}
    n_labelled = sum(any((r.get(c) or "").strip() for c in team) for r in rows)
    out["labelled_rows"] = n_labelled
    if not n_labelled:
        out["note"] = "No team ratings yet: fill the team_level_* columns (one per rater) first."
    print(json.dumps(out, indent=1))


def cmd_stories(a):
    recs = [json.load(open(p)) for p in sorted(glob.glob(os.path.join(a.run, "round_*.json")))]
    items = []
    for r in recs:
        mv = {f: (d.get("move") or "") for f, d in (r.get("moves") or {}).items()}
        for s in r.get("scenarios", []):
            items.append({"id": f"r{r['round']:03d}_{s['scenario_id']}", "round": r["round"],
                          "moves": " | ".join(f"{f}: {m}" for f, m in mv.items()),
                          "tags": json.dumps(s.get("tags", {})), "title": s.get("title", ""),
                          "narrative": s.get("narrative", ""), "plausible_tuomas": "", "notes": ""})
    random.Random(a.seed).shuffle(items)
    items = sorted(items[:a.n], key=lambda x: x["id"])
    if not items:
        sys.exit(f"no scenarios found in {a.run}")
    with open(a.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(items[0]))
        w.writeheader(); w.writerows(items)
    print(f"wrote {len(items)} stories to {a.out}; fill plausible_tuomas with yes/no")


def cmd_plaus(a):
    rows = list(csv.DictReader(open(a.csv)))
    lab = {r["id"]: r["plausible_tuomas"].strip().lower() for r in rows if r["plausible_tuomas"].strip()}
    out = {"labelled": len(lab), "tuomas_pass_rate": (sum(v.startswith("y") for v in lab.values()) / len(lab)) if lab else None}
    if a.judge:
        j = {r["id"]: r["plausible"].strip().lower() for r in csv.DictReader(open(a.judge))}
        both = [k for k in lab if k in j]
        out["judge_agreement"] = (sum(lab[k][:1] == j[k][:1] for k in both) / len(both)) if both else None
        out["judge_pass_rate"] = (sum(j[k].startswith("y") for k in j) / len(j)) if j else None
        out["criterion_10_pass"] = out["judge_pass_rate"] is not None and out["judge_pass_rate"] >= 0.8
    print(json.dumps(out, indent=1))


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    k = sp.add_parser("kappa"); k.add_argument("csv"); k.add_argument("--rater")
    s = sp.add_parser("stories"); s.add_argument("run"); s.add_argument("--n", type=int, default=30)
    s.add_argument("--seed", type=int, default=1); s.add_argument("--out", default="sim/data/plausibility_labels.csv")
    p = sp.add_parser("plaus"); p.add_argument("csv"); p.add_argument("--judge")
    a = ap.parse_args()
    {"kappa": cmd_kappa, "stories": cmd_stories, "plaus": cmd_plaus}[a.cmd](a)


if __name__ == "__main__":
    main()
