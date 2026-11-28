"""The three LLM roles: firm strategist, scenario generator (dungeon master), effect evaluator.
Each has a system prompt, a validator for its JSON output and a fallback."""
import json
import zlib

from .effects import ALL_TARGETS, MONEY_TARGETS, STOCK_TARGETS, TARGET_DOC, X_TARGETS, validate_effect

FIRM_TARGETS = X_TARGETS + STOCK_TARGETS + MONEY_TARGETS

# ---------------------------------------------------------------- firm LLM
FIRM_SYSTEM = """You run strategy for firm {firm_id}, one of {n} firms selling differentiated industrial equipment.
Prices are set automatically each month as a Nash equilibrium from every firm's inputs; you do NOT set prices.
Your lever is one strategic move per month, in free text: e.g. invest in capacity or R&D, cut costs, a marketing push,
enter or leave a market, a partnership, lobbying, anything a real firm could do. Respect your cash.
Objective: maximise discounted future profit (discount rate {disc:.0%}/yr). The game has no fixed end: value profits
far in the future too, discounted at that rate. Money is EUR million per month.
Reply with JSON only: {{"move": "<at most {words} words>", "rationale": "<one sentence>"}}"""


def firm_user(view):
    return "Your information this month (public + your private data):\n" + json.dumps(view, indent=1)


def validate_firm(d, words=60):
    move = str(d.get("move", "")).strip()
    if not move:
        raise ValueError("empty move")
    w = move.split()
    if len(w) > words * 1.5:
        move = " ".join(w[: int(words * 1.5)])
    return {"move": move, "rationale": str(d.get("rationale", ""))[:300]}


FIRM_FALLBACK = {"move": "Hold course: no strategic change this month.", "rationale": "fallback (LLM output invalid)"}

# ---------------------------------------------------------------- scenario generator
GEN_SYSTEM = """You are the neutral game master of a market simulation. You are not a player.
You see the full state and every firm's private strategic move for this month, including the player's firm.
Write between {kmin} and {kmax} distinct, plausible scenarios for what happens next month as ALL these moves
play out together.

Rules:
1. Every scenario must say what happens to EVERY firm's move, one short sentence per firm in "outcomes".
   No firm's move may be ignored, however odd it is.
2. Scenarios differ mainly in how the moves execute: which succeed, partly succeed, are delayed or fail,
   and how rivals react. At most one scenario may add an outside event (demand, input costs, regulation).
   Include one 'mostly status quo' scenario.
3. Judge feasibility from each firm's cash, stocks and the real market (industrial dosing pumps). A move far
   outside that market, or beyond the firm's cash, mostly spends money with little or no sales effect; say so.
4. Work through real mechanisms (costs, demand, capacity, access, investments, market conditions), never luck,
   windfalls or unexplained money.
5. Do NOT write numbers for market shares, cash, profits, prices or sales. The simulation computes them from
   the effects. Describe only direction and size in words (slight, moderate, large).
Do not assign probabilities. Reply with JSON only:
{{"scenarios": [{{"title": "<short>", "summary": "<one sentence>",
  "outcomes": {{{outcome_keys}}}}}]}}"""


def gen_system(kmin, kmax, firm_ids):
    keys = ", ".join(f'"{f}": "<what happens to {f}\'s move>"' for f in firm_ids)
    return GEN_SYSTEM.format(kmin=kmin, kmax=kmax, outcome_keys=keys)


def gen_user(state_view, moves):
    return json.dumps({"state": state_view, "strategic_moves": moves}, indent=1)


def validate_gen(d, kmin, kmax, firm_ids=None):
    """With firm_ids, each scenario needs an outcome for every firm's move; the narrative is the summary followed
    by those outcomes, so the evaluator and the decision model read one text that covers every mover."""
    sc = d.get("scenarios")
    if not isinstance(sc, list):
        raise ValueError("scenarios must be a list")
    out = []
    for s in sc:
        if not isinstance(s, dict):
            continue
        if firm_ids:
            oc = s.get("outcomes") if isinstance(s.get("outcomes"), dict) else {}
            if any(not str(oc.get(f, "")).strip() for f in firm_ids):
                continue   # a scenario that skips a firm's move is dropped
            text = " ".join([str(s.get("summary") or s.get("narrative") or "").strip()]
                            + [f"{f}: {str(oc[f]).strip()}" for f in firm_ids]).strip()
            out.append({"title": str(s.get("title", "untitled"))[:120], "narrative": text[:1500],
                        "outcomes": {f: str(oc[f]).strip()[:400] for f in firm_ids}})
        elif str(s.get("narrative", "")).strip():
            out.append({"title": str(s.get("title", "untitled"))[:120],
                        "narrative": str(s["narrative"])[:1200]})
    if len(out) < kmin:
        raise ValueError(f"need at least {kmin} scenarios, got {len(out)}")
    out = out[:kmax]
    for k, s in enumerate(out, 1):
        s["scenario_id"] = f"s{k}"
    return {"scenarios": out}


def gen_fallback(kmin):
    return {"scenarios": [{"title": f"Status quo {k}", "narrative": "Nothing material changes."}
                          for k in range(1, kmin + 1)]}

# ---------------------------------------------------------------- effect evaluator
EVAL_SYSTEM = """You translate market scenarios into numeric effects for a simulation.
Firms: {firms}. Markets: {markets}. Money is EUR million per month; a firm's monthly revenue is about {rev:.0f}.
Allowed targets (use these exact names):
{targets}
Rules: map each effect to inputs/stocks first (marginal_cost, appeal, capacity, market_access, fixed_cost,
invest_capacity, invest_knowledge, customer_base). Demand changes go to appeal, market_access or expenditure; cost
changes go to marginal_cost or fixed_cost. 'wildcard' is ONLY for a concrete one-off payment that none of these can
express (a fine, a legal settlement, a one-off contract fee, a subsidy); its note must name that cause as stated in
the narrative. Never use wildcard for luck, windfalls or a strategy "paying off".
Effects are either one-off money (wildcard) or permanent (everything else). Keep magnitudes realistic and small.
A capacity or R&D build-up that costs money must use invest_capacity / invest_knowledge (with its EUR amount),
not a free 'capacity' or 'appeal' multiplier; those multipliers are for shocks (outage, product recall, regulation).
Give effects for every firm whose outcome changes anything. A move that spends money costs that money even if
the outcome says it fails (use invest_* or fixed_cost with the amount the move states, within the firm's cash);
a failed project adds cost but no capacity or appeal gain.
A scenario may have zero effects. Reply with JSON only:
{{"scenarios": [{{"scenario_id": "s1", "effects": [{{"firm_id": "F1 or all", "market_id": "M1 or all", "target": "...", "op": "add|mul", "value": 0.0, "note": "<why>"}}]}}]}}"""


def eval_system(firm_ids, market_ids, rev, stocks_cfg=None):
    """stocks_cfg: the run's config["stocks"], so the lags the evaluator is told match the engine's."""
    if stocks_cfg is None:
        from .config import DEFAULT_CONFIG
        stocks_cfg = DEFAULT_CONFIG["stocks"]
    lags = {"capacity_lag": stocks_cfg["capacity_build_lag_rounds"], "knowledge_lag": stocks_cfg["knowledge_lag_rounds"]}
    t = "\n".join(f"- {k}: {TARGET_DOC[k].format(**lags)}" for k in ALL_TARGETS)
    return EVAL_SYSTEM.format(firms=", ".join(firm_ids), markets=", ".join(market_ids), rev=rev, targets=t)


def eval_user(state_view, moves, scenarios):
    return json.dumps({"state": state_view, "strategic_moves": moves,
                       "scenarios": [{k: s[k] for k in ("scenario_id", "title", "narrative")} for s in scenarios]},
                      indent=1)


def make_eval_validator(scenarios, firm_ids, market_ids, limits, rev):
    ids = [s["scenario_id"] for s in scenarios]

    def validate(d):
        by_id = {}
        for s in d.get("scenarios", []) or []:
            if isinstance(s, dict) and s.get("scenario_id") in ids:
                by_id[s["scenario_id"]] = s.get("effects") or []
        if not by_id:
            raise ValueError("no scenario ids matched")
        out = {}
        for i in ids:
            ok, bad = [], []
            for e in by_id.get(i, []):
                e = e if isinstance(e, dict) else {}
                # firm_id "all" (or missing on a firm-level target) expands to one effect per firm
                if e.get("target") in FIRM_TARGETS + ["tariff_pct"] and e.get("firm_id") in (None, "", "all"):
                    expanded = [{**e, "firm_id": f} for f in firm_ids]
                else:
                    expanded = [e]
                for ee in expanded:
                    ce, why = validate_effect(ee, firm_ids, market_ids, limits, rev)
                    (ok.append(ce) if ce else bad.append({"effect": ee, "reason": why}))
            out[i] = {"effects": ok, "rejected": bad, "missing_from_llm": i not in by_id}
        return out
    return validate


# ---------------------------------------------------------------- mock outputs (no network)
def mock_fn_factory(rng, seed=0):
    def mock(role, user):
        if role.startswith("firm"):
            fid = role.split(":")[1]
            opts = [f"{fid} invests 5 in new capacity.", f"{fid} launches a cost-cutting programme.",
                    f"{fid} spends 3 on R&D for a better pump.", f"{fid} runs a marketing push."]
            # firm calls run in parallel threads, so a shared RNG would make the choice depend on thread
            # order; derive it from the call's own content instead (deterministic for a given seed and state)
            k = zlib.crc32((role + user).encode()) ^ int(seed)
            return {"move": opts[k % len(opts)], "rationale": "mock"}
        if role == "generator":
            ids = json.loads(user)["state"]["firm_ids"]
            oc = lambda txt: {f: f"{f}'s move {txt}." for f in ids}   # noqa: E731
            return {"scenarios": [{"title": "Status quo", "narrative": "Moves have little effect.", "summary": "Moves have little effect.", "outcomes": oc("has little effect")},
                                  {"title": "Moves succeed", "narrative": "Firms execute well.", "summary": "Firms execute well.", "outcomes": oc("goes to plan")},
                                  {"title": "Demand dip", "narrative": "Customers delay orders.", "summary": "Customers delay orders.", "outcomes": oc("is slowed by weaker demand")}]}
        if role == "evaluator":
            ids = json.loads(user)["state"]["firm_ids"]
            firms = [ids[i % len(ids)] for i in range(3)]   # works for any number of firms
            return {"scenarios": [
                {"scenario_id": "s1", "effects": []},
                {"scenario_id": "s2", "effects": [
                    {"firm_id": firms[0], "market_id": "all", "target": "invest_capacity", "op": "add", "value": 5, "note": "mock"},
                    {"firm_id": firms[1], "market_id": "all", "target": "marginal_cost", "op": "mul", "value": 0.98, "note": "mock"},
                    {"firm_id": firms[2], "market_id": "all", "target": "wildcard", "op": "add", "value": -1.0, "note": "one-off legal settlement payment"}]},
                {"scenario_id": "s3", "effects": [
                    {"market_id": "all", "target": "expenditure", "op": "mul", "value": 0.97, "note": "mock"}]}]}
        raise ValueError(role)
    return mock
