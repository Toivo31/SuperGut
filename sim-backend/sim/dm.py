"""Dungeon master, Slice 1 (docs/dm-spec.md section 11).

The LLMs imagine and classify; code holds the dice, the money and the prices.
  firm LLM     -> free-text move + budget (EUR M) + rationale
  code         -> normalise: parse budget, cap at cash, mark no-roll, strip numbers and claims of ease
  narrator LLM -> 3-6 scenarios: cause, driver, outcome tag per move, mechanism, narrative, title (no money)
  code         -> die check (+ one re-ask, then code templates)
  mapper LLM   -> per scenario: lines {firm, input, direction, size on a fixed scale, funded|external, quote}
  code         -> aims from success scenarios, coverage, odds, allotments, overruns, priors, ledger checks
Slice 1 has no rater: every roll move gets config dm.default_level (standard) and counts as in-domain.
Tier 1 dynamics (dm.dynamics, research 'Nonlinear dynamics for the DM'):
  rater LLM    -> level + price multiplier from a menu, blind to budget and firm; code bounds it (sim/precedents.py)
  event pool   -> outside events drawn in code (sim/events.py); outside scenarios narrate them, with no effects
"""
import copy
import json
import math
import re
import time
import zlib

import numpy as np

from .yardstick import (INPUTS, SHORTFALL_TAGS, SIZE_SCALE, SUCCESS_TAGS, TAGS, Yardstick, band_odds,
                        delivered_eur, draw_overrun, headroom, is_no_roll, parse_budget, scenario_priors,
                        stock_modifier, strip_move, uplift)
from .params import P
from .precedents import PrecedentBook, signs_of, tokens
from .precedents import combine as pcombine
from .rater import RATER_LEVELS, make_rater_validator, mock_rater, rater_system, rater_user
from .rulebook import modifier_points, scenario_mix
from .llm import SystemPrompt

# ------------------------------------------------------------------ firm prompt (DM mode)
FIRM_SYSTEM = """You are the CEO of one of {n} similar industrial equipment makers (pumps and
separators) selling in the same market. One round is one month. Your goal is to maximise your firm's
discounted profit (discount rate {disc:.0%} a year). The game has no fixed end, so profits years ahead
count too, discounted at that rate.

Each month you make ONE strategic move in plain words (at most {words} words) and give it a budget in EUR
million. Any plausible business move is allowed: R&D, capacity, marketing, sales offices, partnerships,
restructuring, service programmes, or holding course. You do not set prices; the market sets them.

A budget under EUR {no_roll}M is treated as a small routine action.

Your private view lists your recent moves and how they turned out. Learn from them: do not repeat a move that
did not pay off, and consider which other lever (cost, product, capacity, reach, customers) now gives the best return.

Reply with JSON only:
{{"move": "<what you do, where, and why it should work>", "budget_eur_m": <number>, "rationale": "<one line>"}}"""


def price_list_text(ys, f):
    rows = [("capacity", 10, "+10% production capacity, arrives in about a month"),
            ("appeal", 1, "+1% product appeal via R&D (also cuts unit cost about 1%), arrives after about 12 months"),
            ("marginal_cost", 1, "-1% unit cost via restructuring, after about 12 months"),
            ("fixed_cost", 1, "-1% fixed cost, after about 12 months"),
            ("customer_base", 1, "+1% installed customer base via sales and service, in about a month"),
            ("market_access", 1, "+1 point of market reach (distribution, new regions), after about 3 months")]
    return "\n".join(f"- {txt}: about EUR {ys.price(f, inp, pct):.1f}M" for inp, pct, txt in rows)


def validate_firm_dm(d, words=60):
    move = str(d.get("move", "")).strip()
    if not move:
        raise ValueError("empty move")
    w = move.split()
    if len(w) > words * 1.5:
        move = " ".join(w[: int(words * 1.5)])
    b = d.get("budget_eur_m", d.get("budget"))
    if b is None:
        raise ValueError("missing budget_eur_m")
    return {"move": move, "budget_raw": b, "rationale": str(d.get("rationale", ""))[:300]}


FIRM_FALLBACK = {"move": "Hold course this month.", "budget_eur_m": 0, "rationale": "fallback"}   # validate_firm_dm reads budget_eur_m

# ------------------------------------------------------------------ narrator
NARRATOR_SYSTEM = """You are the game master of a business strategy game about {n} industrial equipment makers
in one market. One round is one month. Each firm has made a move. Imagine what happens next month.

Write {kmin}-{kmax} different possible futures (scenarios). For each scenario, in this field order:
- "cause": the concrete thing that drives this future (an action, a person, a supplier, a customer, a rule).
- "driver": "moves" if it comes from the firms' own moves, "rival_reaction" if a firm reacts to another's move,
  "outside_event" if something no firm chose happens, "none" for the quiet scenario.
- "event_type": one word for the kind of driver: supplier, demand, regulation, labour, technology, logistics,
  finance, rival, customer, or none.
- "tags": for EVERY firm listed under ROLL MOVES, how its move turns out: "success", "success_with_cost"
  (delivered but over budget or late), "partial" (only part delivered), or "failure" (not delivered; the money
  is spent anyway).
- "mechanism": one sentence on how the cause leads to the outcome.
- "narrative": 2-3 sentences, concrete and plausible.
- "tail": "negative" or "positive" if this scenario is a tail event (an unlikely, extreme turn), else "none".
- "title": 2-6 neutral words, written last.

Rules you must follow:
1. Every firm with a roll move needs at least one scenario where its move is "partial" or "failure", with a cause
   tied to that firm, and at least one where it is "success" or "success_with_cost".
2. At least one scenario is driven by something no firm chose (outside_event or rival_reaction). Avoid these
   recent event types: {recent}.
3. Exactly one scenario is quiet: driver "none", event_type "none", nothing new happens, moves play out as
   planned (tag them "success").
4. Never write money amounts, percentages or numbers of euros. You may say "over budget" or "scaled back".
5. Never talk about prices, price cuts, price wars or market growth: the market sets those.
6. Titles are neutral: no words like success, win, triumph, boom, breakthrough, disaster.
7. Always make at least one scenario (never the quiet one) a tail event: an unlikely, dramatic, concrete turn
   that a reader would call a shock, not a routine delay. Tie it to a firm's move, its outcome or a rival's
   reaction: a key customer walks out after a failed delivery, a fire at the new line, a product recall, staff
   quitting en masse, or (rarely) a surprise large order. Name the shock in the title and in the narrative, and
   say which firm it hits. Most tails are negative. A tail still follows rules 1-6 and never invents an outside
   event beyond those given.
8. Every narrative says what happens to EVERY firm's move, one clause per firm, and states plainly whether it
   was delivered, partly delivered, delayed or not delivered, matching its tag.
9. Look at how the moves affect each other. When several firms draw on the same thing this month (R&D
   engineers, technicians, suppliers, dealers, customers, a region), write at least one scenario where they compete
   for it: if all fund R&D, engineers get scarce and dear. Only firms whose own moves use that thing are affected;
   a firm that did nothing related is not hit.
10. Be strictly neutral: favour no firm over another, whoever plays it (an LLM or a human). Judge every firm by
   the same standard; good and bad turns fall on firms only through their moves and situation.

Reply with JSON only: {{"scenarios": [{{"cause": "...", "driver": "...", "event_type": "...", "tags": {{"F1": "..."}},
"mechanism": "...", "narrative": "...", "tail": "none", "title": "..."}}]}}"""


RULE1 = ('1. Every firm with a roll move needs at least one scenario where its move is "partial" or "failure", with a cause\n'
         '   tied to that firm, and at least one where it is "success" or "success_with_cost".\n')
RULE3_TAG = 'planned (tag them "success").'
assert RULE1 in NARRATOR_SYSTEM and RULE3_TAG in NARRATOR_SYSTEM


def events_text(ev):
    """Narrator context: this month's outside events are facts decided by the game, plus the likeliest risks."""
    fired = [e["text"] for e in ev.get("fired", [])]
    lines = ["OUTSIDE EVENTS THIS MONTH (facts, already decided by the game; do not change or add to them):"]
    lines += [f"- {x}" for x in fired] or ["- none"]
    hz = [f"{h['event_id'].replace('_', ' ')} at {h['firm_id']}" for h in ev.get("hazards", [])]
    if hz:
        lines.append("Risks in the air (may be mentioned as worries, not as happening): " + "; ".join(hz))
    lines.append("An outside_event scenario must tell the story of these facts or risks. It changes no numbers: the "
                 "game applies event effects itself.")
    return "\n".join(lines)


def guessed_aim(move):
    inp = guess_input(move or "")
    return [{"input": inp, "direction": "down" if inp in ("marginal_cost", "fixed_cost") else "up"}] if inp else []


def collisions(guessed, roll):
    """Groups of firms whose moves aim at the same input this month (e.g. everyone expanding market access)."""
    by = {}
    for f in roll:
        for a in guessed.get(f, []):
            by.setdefault(a["input"], []).append(f)
    return {k: v for k, v in by.items() if len(v) > 1}


def scenario_plan_dc(roll, k, mix, coll):
    """Tier 1 plan: the rater's DC sets how many scenarios show each move working (D&D check, sim/rulebook.py).
    Every move keeps at least one success scenario and one shortfall scenario."""
    lines = [f"PLAN: write exactly {k} scenarios. One is quiet (driver \"none\", every roll move \"success\"). "
             "One is driven by something no firm chose (outside_event or rival_reaction).",
             "Each move has a difficulty set by the referee. Tag it success or success_with_cost in EXACTLY the number "
             "of scenarios given (the quiet one counts), and partial or failure in the rest, with a cause tied to that firm:"]
    for f in roll:
        mx = mix[f]
        lines.append(f"- {f}: {mx['level'].replace('_', ' ')} (DC {mx['dc']}): works in {mx['success_like']} of {k}, "
                     f"falls short in {mx['shortfall']}.")
    if coll:
        groups = "; ".join(f"{', '.join(v)} all aim at {i.replace('_', ' ')}" for i, v in coll.items())
        lines.append(f"INTERACTIONS: {groups}. At least one scenario must show these moves colliding: competing for the "
                     "same customers, distributors, engineers or suppliers, so costs rise, timelines slip or one firm "
                     "gets there first. Use driver \"rival_reaction\" or \"moves\" and name the firms.")
    else:
        lines.append("Moves affect each other: where one firm's move changes another's chances, show it.")
    return "\n".join(lines)


def mix_check(scenarios, mix):
    """Soft check: each move's number of working scenarios is within one of the DC target. Re-asked, never templated."""
    v = []
    for f, mx in mix.items():
        got = sum(1 for s in scenarios if s["tags"].get(f) in SUCCESS_TAGS)
        if abs(got - mx["success_like"]) > 1:
            v.append(f"DC mix: {f} works in {got} scenarios, the plan says {mx['success_like']}")
    return v


# ------------------------------------------------------------------ roll first (dm.outcome_source "d20" | "jev")
def roll_d20(rng, level, mod_points):
    """One D&D check: d20 + modifier against the DC. Returns the roll record; degrees as in sim/rulebook.py."""
    if level == "no_roll":
        return {"level": level, "dc": None, "d20": None, "modifier": 0.0, "total": None, "margin": None,
                "outcome": "success", "source": "no_roll"}
    dc = P("dc_table")[level]
    d = int(rng.integers(1, 21))
    total = d + mod_points
    margin = total - dc
    a, b = P("success_at_cost_margin"), P("failure_margin")
    out = ("success" if margin >= 0 else "success_with_cost" if margin >= -a
           else "partial" if margin > -b else "failure")
    return {"level": level, "dc": dc, "d20": d, "modifier": round(mod_points, 2), "total": round(total, 2),
            "margin": round(margin, 2), "outcome": out, "source": "d20"}


def scenario_plan_rolled(roll, k, rolls, coll):
    """Roll-first plan: every move's outcome is already decided; scenarios differ only in consequences."""
    lines = [f"PLAN: write {k} scenarios. The referee has ALREADY ROLLED each move's outcome. Tag EVERY scenario "
             "with exactly these tags and tell each outcome plainly:"]
    lines += [f"- {f}: {rolls[f]['outcome']}" for f in roll]
    lines += ["The scenarios differ in what happens NEXT because of these outcomes: how the outcomes play out, how "
              "the moves interact, how rivals react, the outside events listed below, and side consequences.",
              "Be inventive with side consequences, including wild but plausible ones (a failed pump project leaves a "
              "test rig that draws an unexpected aerospace customer; a rival's success poaches your engineers). "
              "Side consequences are small: they never undo or reverse a rolled outcome.",
              "Every scenario except the quiet one gives EVERY firm listed above one concrete side consequence of its "
              "own outcome, different from scenario to scenario: something that changes its customers, capacity, costs, "
              "reach or product appeal (a failed project can still leave something useful, or cost goodwill). "
              "Winning or losing market share alone is not a consequence: the market works that out.",
              'One scenario is quiet: driver "none", nothing happens beyond the rolled outcomes. At least one is '
              "driven by something no firm chose (outside_event or rival_reaction)."]
    if coll:
        groups = "; ".join(f"{', '.join(v)} all aim at {i.replace('_', ' ')}" for i, v in coll.items())
        lines.append(f"INTERACTIONS: {groups}. At least one scenario must show these moves colliding.")
    return "\n".join(lines)


def die_check_rolled(scenarios, rolls, recent_types, kmin, kmax):
    """Die check when outcomes are rolled first: the shape rules only (tags are enforced by code afterwards)."""
    v = [x for x in die_check(scenarios, [], [], recent_types, kmin, kmax)]
    for s in scenarios:
        for f, r in rolls.items():
            if s["tags"].get(f) != r["outcome"]:
                v.append(f"{s['scenario_id']}: {f} must be tagged {r['outcome']} (rolled), got {s['tags'].get(f)}")
    return v


def rolled_fill(scenarios, rolls, recent_types, kmax):
    """Repairs for the roll-first flow: rolled tags everywhere, word fixes, a quiet and an outside scenario."""
    sc, filled = template_fill(scenarios, [], [], recent_types, kmax)
    for s in sc:
        s["tags"] = {**s.get("tags", {}), **{f: r["outcome"] for f, r in rolls.items()}}
    return sc, filled


def scenario_plan(roll, kmax):
    """A slot plan that satisfies the die check by construction (spec step 4); the narrator fills in the story."""
    lines = ["PLAN (follow it; one scenario per line):",
             '- Quiet: driver "none", event_type "none", every roll move tagged "success".',
             '- Outside: driver "outside_event" or "rival_reaction", a concrete cause no firm chose; tag each roll move as that cause would affect it.']
    own = roll[:max(0, kmax - 2)]
    for f in own:
        lines.append(f'- {f} stumbles: driver "moves", the cause is a problem inside {f}\'s own move (write "{f}" in the cause), '
                     f'{f} tagged "partial" or "failure"; other firms may have any tag.')
    rest = roll[len(own):]
    if rest:
        lines.append("- Firms " + ", ".join(rest) + ": put each one's own problem into the Outside scenario, naming the firm in its cause or mechanism.")
    if len(lines) - 1 < kmax:
        lines.append("- You may add one more scenario of any kind.")
    return "\n".join(lines)


def _np(o):
    """json default: numpy scalars (np.bool_, np.float64 ...) to Python values."""
    if isinstance(o, np.generic):
        return o.item()
    raise TypeError(f"not JSON serializable: {type(o).__name__}")


def narrator_view(public):
    """What the narrator sees of the market: shares and last month's moves, no prices, growth or market size
    (rule 5: those are the market's job, and showing them invites the narrator to write about them)."""
    mk = {m: {"shares": {f: round(v, 3) for f, v in d.get("shares", {}).items()}} for m, d in public.get("markets", {}).items()}
    out = {"markets": mk, "previous_round_moves": public.get("previous_round_moves", {})}
    if public.get("news"):   # human-control headlines (sim/control.py); absent otherwise
        out["news"] = public["news"]
    return out


def narrator_user(public, moves_view, recent_reask=None):
    txt = {"market_last_month": narrator_view(public), "moves": moves_view}
    u = "Current situation and this month's moves:\n" + json.dumps(txt, indent=1, default=_np)
    if recent_reask:
        u += "\n\nYour previous scenario set broke these rules; fix them and reply with the full set:\n- " + \
             "\n- ".join(recent_reask)
        if any("prices or market growth" in v for v in recent_reask):
            u += "\n(Do not use the words price, pricing, discount, price war, margin or market growth anywhere.)"
    return u


SUCCESS_WORDS = re.compile(r"\b(success\w*|win|wins|winning|triumph\w*|boom\w*|breakthrough\w*|disaster\w*|"
                           r"soar\w*|skyrocket\w*|victor\w*)\b", re.I)
PRICE_WORDS = re.compile(r"\b(price[sd]?|pricing|price war|discount\w*|cheaper prices|market growth|"
                         r"market (?:boom|expands|grows|shrinks))\b", re.I)
MONEY_WORDS = re.compile(r"(€|\beur\b|\busd\b|\$|\b\d+(?:[.,]\d+)?\s*(?:m|mn|million|bn|billion|k|%|percent)\b)",
                         re.I)
DRIVERS = ("moves", "rival_reaction", "outside_event", "none")


def validate_narrator(d, kmin, kmax, roll_firms):
    if isinstance(d, dict) and d.get("_fallback"):
        return {"scenarios": []}                     # LLM failed twice: code templates build the whole set
    sc = d.get("scenarios") if isinstance(d, dict) else None
    if not isinstance(sc, list) or not sc:
        raise ValueError("no scenarios")
    out = []
    for i, s in enumerate(sc[:kmax]):
        if not isinstance(s, dict):
            continue
        tags = s.get("tags") if isinstance(s.get("tags"), dict) else {}
        tags = {str(k): str(v).strip().lower() for k, v in tags.items()}
        out.append({"scenario_id": f"s{len(out) + 1}",
                    "cause": str(s.get("cause", ""))[:300], "driver": str(s.get("driver", "")).strip().lower(),
                    "event_type": str(s.get("event_type", "")).strip().lower()[:30],
                    "tags": {f: tags.get(f) for f in roll_firms},
                    "mechanism": str(s.get("mechanism", ""))[:400], "narrative": str(s.get("narrative", ""))[:900],
                    "tail": _tail(s.get("tail")),
                    "title": str(s.get("title", ""))[:80], "source": "narrator"})
    if len(out) < 1:
        raise ValueError("no usable scenarios")
    return {"scenarios": out}


def _tail(x):
    """Tail-event label: "negative", "positive" or "none" (anything else, including true, reads as negative)."""
    if x is True:
        return "negative"
    v = str(x or "none").strip().lower()
    return v if v in ("negative", "positive", "none") else ("none" if v in ("false", "no", "") else "negative")


def die_check(scenarios, roll_firms, funded_firms, recent_types, kmin, kmax):
    """Spec step 4. Returns a list of violations (empty = pass)."""
    v = []
    if not kmin <= len(scenarios) <= kmax:
        v.append(f"need {kmin}-{kmax} scenarios, got {len(scenarios)}")
    if scenarios and not any(s.get("tail") in ("negative", "positive") and s.get("driver") != "none"
                             for s in scenarios):
        v.append('no tail scenario: make at least one non-quiet scenario a tail event (tail "negative" or "positive")')
    for s in scenarios:
        for f in roll_firms:
            if s["tags"].get(f) not in TAGS:
                v.append(f"{s['scenario_id']}: missing or invalid tag for {f}")
        if s["driver"] not in DRIVERS:
            v.append(f"{s['scenario_id']}: driver must be one of {DRIVERS}")
        if SUCCESS_WORDS.search(s["title"]):
            v.append(f"{s['scenario_id']}: title uses a success/failure word")
        text = " ".join([s["cause"], s["mechanism"], s["narrative"], s["title"]])
        pw = PRICE_WORDS.search(text)
        if pw:
            v.append(f"{s['scenario_id']}: talks about prices or market growth (\"{pw.group(0)}\")")
        if MONEY_WORDS.search(text):
            v.append(f"{s['scenario_id']}: contains a money amount or percentage")
    for f in roll_firms:
        short = [s for s in scenarios if s["tags"].get(f) in SHORTFALL_TAGS
                 and f.lower() in (s["cause"] + " " + s["mechanism"] + " " + s["narrative"]).lower()]
        if not short:
            v.append(f"{f}: needs a partial or failure scenario with a cause tied to {f}")
    for f in funded_firms:
        if not any(s["tags"].get(f) in SUCCESS_TAGS for s in scenarios):
            v.append(f"{f}: needs a success or success_with_cost scenario")
    ext = [s for s in scenarios if s["driver"] in ("rival_reaction", "outside_event")]
    if not ext:
        v.append("needs a scenario driven by something no firm chose (outside_event or rival_reaction)")
    elif all(s["event_type"] in recent_types for s in ext) and recent_types:
        v.append(f"the outside/rival scenario repeats a recent event type ({', '.join(sorted(recent_types))})")
    quiet = [s for s in scenarios if s["driver"] == "none"]
    if len(quiet) != 1:
        v.append(f"needs exactly one quiet scenario (driver none), got {len(quiet)}")
    return v


def template_fill(scenarios, roll_firms, funded_firms, recent_types, kmax, moves=None):
    """Code templates for whatever the die check still misses after the re-ask. Returns (scenarios, filled)."""
    sc = [copy.deepcopy(s) for s in scenarios]
    filled = []
    before = json.dumps(sc, sort_keys=True, default=_np)
    for s in sc:   # repair fields code can fix without inventing content
        for f in roll_firms:
            if s["tags"].get(f) not in TAGS:
                s["tags"][f] = "success" if s["driver"] == "none" else "partial"
        if s["driver"] not in DRIVERS:
            s["driver"] = "moves"
        if SUCCESS_WORDS.search(s["title"]):
            s["title"] = SUCCESS_WORDS.sub("", s["title"]).strip() or "Month ahead"
        for k in ("cause", "mechanism", "narrative", "title"):
            s[k] = MONEY_WORDS.sub("", s[k])
            s[k] = PRICE_WORDS.sub("terms", s[k])
    quiet = [s for s in sc if s["driver"] == "none"]
    for s in quiet[1:]:
        s["driver"] = "moves"
    if json.dumps(sc, sort_keys=True, default=_np) != before:
        filled.append("code repair of narrator fields")
    base_tags = lambda tag_for: {f: tag_for(f) for f in roll_firms}   # noqa: E731

    def add(s):
        s.setdefault("tail", "none")
        s["scenario_id"] = "tmp"
        sc.append(s)
        filled.append(s["title"])

    if not quiet:
        add({"cause": "No new event; every firm carries out its plan.", "driver": "none", "event_type": "none",
             "tags": base_tags(lambda f: "success"), "mechanism": "Moves play out as planned.",
             "narrative": "A quiet month. Each firm carries out its plan and nothing outside changes.",
             "title": "A quiet month", "source": "template"})
    for f in funded_firms:
        if not any(s["tags"].get(f) in SUCCESS_TAGS for s in sc):
            add({"cause": f"{f}'s team delivers the planned work.", "driver": "moves", "event_type": "none",
                 "tags": base_tags(lambda g: "success" if g == f else "success"),
                 "mechanism": f"{f}'s move is delivered as planned.",
                 "narrative": f"{f} completes its planned move on schedule: {_mv(moves, f)}.",
                 "title": f"{f} delivers its plan",
                 "source": "template"})
    for f in roll_firms:
        if not any(s["tags"].get(f) in SHORTFALL_TAGS and f.lower() in
                   (s["cause"] + s["mechanism"] + s["narrative"]).lower() for s in sc):
            add({"cause": f"{f}'s project team runs into execution problems.", "driver": "moves",
                 "event_type": "none", "tags": base_tags(lambda g: "partial" if g == f else "success"),
                 "mechanism": f"Key people at {f} are stretched, so only part of the move is delivered.",
                 "narrative": f"{f}'s move ({_mv(moves, f)}) runs into execution problems: key people are stretched, "
                              "milestones slip and only part of it is delivered this month. The other firms carry "
                              "out their plans.",
                 "title": f"{f} falls short", "source": "template"})
    ext = [s for s in sc if s["driver"] in ("rival_reaction", "outside_event")]
    if not ext or all(s["event_type"] in recent_types for s in ext) and recent_types:
        kinds = [k for k in ("logistics", "supplier", "regulation", "labour") if k not in recent_types] or ["logistics"]
        add({"cause": "A shipping disruption delays component deliveries to all firms.", "driver": "outside_event",
             "event_type": kinds[0], "tags": base_tags(lambda g: "success_with_cost"),
             "mechanism": "Late components slow every firm's projects and raise their cost.",
             "narrative": "A shipping disruption delays components across the industry; projects go ahead late and "
                          "over budget.", "title": "Component deliveries slip", "source": "template"})
    fillers = [("A key customer postpones a large order to next quarter.", "customer", "Order postponed"),
               ("A new safety standard for pressure equipment is announced.", "regulation", "New safety standard"),
               ("A supplier of seals raises its lead times.", "supplier", "Longer seal lead times")]
    for cause, et, title in fillers:
        if len(sc) >= 3:
            break
        if et in recent_types:
            continue
        add({"cause": cause, "driver": "outside_event", "event_type": et, "tags": base_tags(lambda g: "success"),
             "mechanism": "An outside change no firm chose.", "narrative": cause + " Firms adjust their plans.",
             "title": title, "source": "template"})
    # keep within kmax: drop narrator scenarios that add no required coverage, from the end
    while len(sc) > kmax:
        for i in range(len(sc) - 1, -1, -1):
            trial = sc[:i] + sc[i + 1:]
            if not die_check(_renum(trial), roll_firms, funded_firms, recent_types, 1, kmax + 99):
                sc = trial
                break
        else:
            sc = sc[:kmax]
    for s in sc:
        if s.get("driver") == "none":
            s["tail"] = "none"                    # the quiet scenario is never the tail
    if sc and not any(s.get("tail") in ("negative", "positive") for s in sc):   # last resort after the re-ask
        cand = [s for s in sc if s["driver"] != "none"] or sc
        pick = next((s for s in cand if any(t in SHORTFALL_TAGS for t in s["tags"].values())), cand[-1])
        pick["tail"] = "negative"
        filled.append(f"tail mark on {pick['title']}")
    return _renum(sc), filled


def _mv(moves, f):
    m = (moves or {}).get(f) or "its planned move"
    return m if len(m) <= 90 else m[:87].rsplit(" ", 1)[0] + "..."


def _renum(sc):
    sc = [copy.deepcopy(s) for s in sc]
    for i, s in enumerate(sc):
        s["scenario_id"] = f"s{i + 1}"
    return sc


# ------------------------------------------------------------------ mapper
MAPPER_SYSTEM = """You translate business scenarios into changes of a firm's inputs. Firms: {firms}.
For a funded move, pick the input the move really works through: R&D and new products -> appeal, plants and
lines -> capacity, sales offices and dealers -> market_access, service and sales drives -> customer_base,
cost programmes -> marginal_cost or fixed_cost (direction down). A move far from the firm's market still
works through the one input it plausibly touches (usually appeal via R&D); never capacity unless it builds plant.
Be strictly neutral: apply the same standard to every firm, whoever plays it.
Inputs: capacity, appeal (how attractive the product is), marginal_cost (cost per unit), fixed_cost,
market_access (share of the market the firm can reach), customer_base (installed customers), and
wildcard (one-off money for the firm, only for a named outside cause such as a fine or a subsidy).

For each scenario, list the changes it implies as lines:
{{"firm_id": "F1", "input": "<input>", "direction": "up" or "down", "size_pct": one of [1, 2, 5, 10, 20],
  "kind": "funded", "external" or "side", "cause_quote": "<words from the narrative that cause it>"}}

- "funded": an improvement to the acting firm's OWN inputs that its move pays for (R&D raises appeal; a new
  plant raises capacity; a sales push raises customer_base; restructuring lowers marginal_cost or fixed_cost;
  a distribution deal raises market_access). Only list funded lines in scenarios where that firm's move is
  tagged success or success_with_cost, and size them to what the move aims to achieve.
- "external": caused by a named outsider or event (a supplier fire lowers capacity; a regulation raises
  marginal_cost; a rival's counter-offer lowers customer_base). Never for a firm's own move.
- "side": a side consequence of a firm's OWN move or its outcome, good or bad, in any tag (a failed project's
  test rig draws a new customer: customer_base up; a public failure hurts the firm's reputation: customer_base
  down). Only for the firm whose OWN move causes it: a hit to F3 caused by F2's move is "external" for F3.
  A change for a firm caused by its own project, failure or success is ALWAYS "side", never "external".
  Pick the input the story names: lost credibility, goodwill or customers -> customer_base down; new customers
  or orders -> customer_base up; stretched or departing staff, rework -> marginal_cost up; a useful by-product
  (a technology, a contact) -> appeal or market_access up; plant damage or idle lines -> capacity down.
  Do not copy the same line for a firm into every scenario: follow what each narrative says.
- In every scenario except the quiet one, give EVERY firm with a budget at least one "side" or "external" line
  for what its narrative says happens to it next (credibility, customers, staff, by-products), even after a failure.
  Never wildcard.
- The scenarios often share the same move outcomes and differ only in what happens next. Map every concrete
  consequence the narrative names for a firm, so that scenarios with different stories get different lines.
- The quiet scenario has no external or side lines.
- Never change prices, market size, market growth or tariffs. Never write euro amounts.
- If a scenario implies no change, give it an empty list.

Reply with JSON only: {{"scenarios": [{{"scenario_id": "s1", "lines": [ ... ]}}]}}"""


def mapper_user(moves_view, scenarios):
    sc = [{"scenario_id": s["scenario_id"], "driver": s["driver"], "tags": s["tags"], "cause": s["cause"],
           "mechanism": s["mechanism"], "narrative": s["narrative"]} for s in scenarios]
    return "Moves:\n" + json.dumps(moves_view, indent=1, default=_np) + "\n\nScenarios:\n" + json.dumps(sc, indent=1, default=_np)


def make_mapper_validator(scenarios, firm_ids):
    ids = {s["scenario_id"] for s in scenarios}

    def v(d):
        sc = d.get("scenarios") if isinstance(d, dict) else None
        if not isinstance(sc, list):
            raise ValueError("no scenarios list")
        out = {sid: {"lines": [], "rejected": []} for sid in ids}
        for s in sc:
            sid = s.get("scenario_id") if isinstance(s, dict) else None
            if sid not in ids:
                continue
            for ln in s.get("lines", []) or []:
                clean, why = clean_line(ln, firm_ids)
                (out[sid]["lines"].append(clean) if clean else out[sid]["rejected"].append({"line": ln, "reason": why}))
        return out
    return v


def clean_line(ln, firm_ids):
    if not isinstance(ln, dict):
        return None, "not an object"
    f = ln.get("firm_id")
    inp = str(ln.get("input", "")).strip()
    kind = str(ln.get("kind", "funded")).strip().lower()
    dirn = str(ln.get("direction", "")).strip().lower()
    if f not in firm_ids:
        return None, f"unknown firm {f!r}"
    if inp not in INPUTS + ["wildcard"]:
        return None, f"input {inp!r} cannot be changed by a scenario (prices, market size and growth are code-owned)"
    if kind not in ("funded", "external", "side"):
        return None, f"kind {kind!r}"
    if dirn not in ("up", "down"):
        return None, f"direction {dirn!r}"
    try:
        size = float(ln.get("size_pct"))
    except (TypeError, ValueError):
        return None, "size_pct missing"
    size = min(SIZE_SCALE, key=lambda x: abs(x - size))          # snap to the fixed scale
    if inp == "wildcard" and kind in ("funded", "side"):
        return None, f"a {kind} line cannot create one-off money"
    if kind == "funded" and improving(inp, dirn) is False:
        return None, "funded lines must improve the firm's own input"
    return {"firm_id": f, "input": inp, "direction": dirn, "size_pct": size, "kind": kind,
            "cause_quote": str(ln.get("cause_quote", ""))[:200]}, None


OWN_MOVE = re.compile(r"\b(its|their|own) (project|move|plan|programme|program|initiative|push|venture)|"
                      r"\bfail\w*|\bfalter\w*|\bsetback|\bdelay\w*|\bstall\w*|\bproject\b|reputation|credibility|"
                      r"goodwill|\bsucce\w*", re.I)
_STOP = {"with", "that", "this", "from", "into", "their", "they", "will", "have", "move", "firm", "month", "build",
         "builds", "make", "makes", "more", "over", "also", "very", "such"}


def improving(inp, dirn):
    if inp in ("marginal_cost", "fixed_cost"):
        return dirn == "down"
    return dirn == "up"


# ------------------------------------------------------------------ the DM round
class DungeonMaster:
    def __init__(self, sim):
        self.sim = sim
        self.cfg = sim.cfg["dm"]
        self.ys = Yardstick(sim)
        self.rng = np.random.default_rng(sim.cfg["seed"] + 7919)   # separate stream: legacy draws unchanged
        self.recent_types = []        # [(round, event_type)]
        dyn = self.cfg.get("dynamics", {})
        self.rater_on, self.events_on = bool(dyn.get("rater")), bool(dyn.get("events"))
        self.book = PrecedentBook(sim) if self.rater_on else None
        self.rate_rng = np.random.default_rng(sim.cfg["seed"] + 15485863)   # own stream for labels and re-checks
        self.ratings_log = []
        self.rater_note = None       # why the decision-model rater fell back to the LLM, for the round log
        self.roll_rng = np.random.default_rng(sim.cfg["seed"] + 31337)       # own stream for the d20 rolls

    # --- firm side
    def firm_system(self, f):
        S = self.sim.cfg["strategy"]
        prefix = FIRM_SYSTEM.format(n=len(self.sim.firm_ids), disc=S["discount_rate_yr"],
                                    words=S["move_max_words"], no_roll=self.cfg["no_roll_threshold_eur_m"])
        suffix = (f"\n\nCurrent firm details: You run firm {f}.\n"
                  "What money buys on average (list prices; ambitious or poorly funded moves can fall short, "
                  "and every funded move can fail):\n" + price_list_text(self.ys, f)
                  + f"\nYour cash headroom is about EUR {headroom(self.sim, f, self.cfg):.0f}M "
                  "(cash minus one month of operating cost). Spending is paid next month.")
        return SystemPrompt(prefix, suffix)

    def normalise(self, moves):
        """Spec step 1. Adds budget_eur_m, budget_source, cash_capped, no_roll, stripped text."""
        out = {}
        for f, mv in moves.items():
            b, src = parse_budget(mv.get("budget_raw"), mv.get("move", ""))
            cash = self.sim.state["firms"][f]["stocks"]["cash"]
            committed = -sum(w["amount"] for w in self.sim.state["firms"][f]["pending_wildcard"]
                             if w["round"] == self.sim.state["round"] + 1 and w["amount"] < 0)
            avail = max(cash - committed, 0.0)
            capped = b > avail
            b_eff = min(b, avail)
            out[f] = {**mv, "budget_eur_m": b_eff, "budget_requested_eur_m": b, "budget_source": src,
                      "cash_capped": capped, "no_roll": is_no_roll(mv.get("move", ""), b_eff, self.cfg),
                      "move_stripped": strip_move(mv.get("move", ""))}
        return out

    # --- the round
    def run(self, t, moves, public, events=None):
        sim, C, S = self.sim, self.cfg, self.sim.cfg["strategy"]
        llm = sim.llm
        nm = self.normalise(moves)
        roll = [f for f in sim.firm_ids if not nm[f]["no_roll"]]
        funded = [f for f in sim.firm_ids if nm[f]["budget_eur_m"] > 0 and not nm[f]["no_roll"]]
        recent = {e for r, e in self.recent_types if r >= t - C["recent_external_rounds"]} - {"none", ""}
        moves_view = {f: {"move": nm[f]["move_stripped"], "needs_roll": not nm[f]["no_roll"]} for f in sim.firm_ids}
        kmin, kmax = S["n_scenarios_min"], S["n_scenarios_max"]
        sysmsg = NARRATOR_SYSTEM.format(n=len(sim.firm_ids), kmin=kmin, kmax=kmax,
                                        recent=", ".join(sorted(recent)) or "none")
        if kmin == kmax:
            sysmsg = sysmsg.replace(f"Write {kmin}-{kmax} ", f"Write exactly {kmin} ")
        sysmsg += "\n\nROLL MOVES (need tags): " + (", ".join(roll) or "none")
        guessed = {f: guessed_aim(nm[f]["move"]) for f in sim.firm_ids}
        self.round_collisions = collisions(guessed, roll)   # who chases the same input this month (external rule)
        ratings, mix, rolls = {}, {}, {}
        src = C.get("outcome_source", "scenarios")
        rolled = src in ("d20", "jev")
        if self.rater_on:
            ratings = self.rate(t, nm, guessed)
        if self.rater_on or rolled:
            for f in roll:
                lvl = ratings[f]["level"] if f in ratings else C["default_level"]
                m = stock_modifier(sim, f, [a["input"] for a in guessed[f]], C, nm[f]["budget_eur_m"])["m"]
                mix[f] = {"level": lvl, "dc": P("dc_table").get(lvl), "modifier_points": modifier_points(m - C["reference_m"]),
                          **scenario_mix(lvl, modifier_points(m - C["reference_m"]), kmax)}
        if rolled:          # roll first: code (or JEV) decides each move's outcome, then the judge writes what follows
            rolls = self.roll_outcomes(t, nm, roll, mix, src)
            sysmsg = sysmsg.replace(RULE1, "1. Every firm's move has an outcome already rolled by the referee (see PLAN): "
                                    "use exactly that tag for the firm in every scenario.\n").replace(
                RULE3_TAG, "planned (keep the rolled tags).")
            sysmsg += "\n\n" + scenario_plan_rolled(roll, kmax, rolls, self.round_collisions)
        elif self.rater_on:   # the DC is set before the story: it shapes how many scenarios of each outcome exist
            sysmsg += "\n\n" + scenario_plan_dc(roll, kmax, mix, collisions(guessed, roll))
        else:
            sysmsg += "\n\n" + scenario_plan(roll, kmax)
        if self.events_on and events is not None:
            sysmsg += "\n\n" + events_text(events)
        log = {"reasks": 0, "die_check": [], "template_filled": [], "dc_mix": mix, "outcome_source": src,
               "rolls": rolls}
        if rolled:
            chk = lambda x: die_check_rolled(x, rolls, recent, kmin, kmax)   # noqa: E731
        else:
            chk = lambda x: die_check(x, roll, funded, recent, kmin, kmax) + mix_check(x, mix)   # noqa: E731
        val = lambda d: validate_narrator(d, kmin, kmax, roll)   # noqa: E731
        fb = {"scenarios": [], "_fallback": True}
        gen, _ = llm.call_json("dm_narrator", sysmsg, narrator_user(public, moves_view), val, fb)
        sc = gen["scenarios"]
        viol = chk(sc)
        log["die_check"].append(viol)
        if viol and C["max_reasks"] > 0:
            log["reasks"] = 1
            gen2, _ = llm.call_json("dm_narrator", sysmsg, narrator_user(public, moves_view, viol), val, fb)
            if gen2["scenarios"]:
                v2 = chk(gen2["scenarios"])
                log["die_check"].append(v2)
                if len(v2) <= len(viol):
                    sc, viol = gen2["scenarios"], v2
        if viol and rolled:
            sc, filled = rolled_fill(sc, rolls, recent, kmax)
            log["template_filled"] = filled
            log["die_check"].append(chk(sc))
        elif viol:
            sc, filled = template_fill(sc, roll, funded, recent, kmax,
                                       {f: nm[f]["move_stripped"] for f in sim.firm_ids})
            log["template_filled"] = filled
            log["die_check"].append(die_check(sc, roll, funded, recent, kmin, kmax))
        if len(sc) < kmin:   # still short after the re-ask and the repairs: pad with outside events until kmin
            pads = [("A key customer postpones a large order to next quarter.", "customer", "Order postponed"),
                    ("A new safety standard for pressure equipment is announced.", "regulation", "New safety standard"),
                    ("A supplier of seals raises its lead times.", "supplier", "Longer seal lead times"),
                    ("A shipping disruption delays component deliveries to all firms.", "logistics",
                     "Component deliveries slip"),
                    ("A large utility delays its tender by a month.", "customer", "Tender delayed")]
            used = {s.get("title") for s in sc}
            for cause, et, title in sorted(pads, key=lambda x: x[1] in recent):
                if len(sc) >= kmin:
                    break
                if title in used:
                    continue
                sc.append({"cause": cause, "driver": "outside_event", "event_type": et,
                           "tags": {f: "success" for f in roll}, "mechanism": "An outside change no firm chose.",
                           "narrative": cause + " Firms adjust their plans.", "title": title, "source": "template"})
                log.setdefault("padded", []).append(title)
            sc = _renum(sc)
        if rolled:           # code enforces: every mover has its rolled outcome in every scenario
            for s in sc:
                s["tags"] = {**s["tags"], **{f: r["outcome"] for f, r in rolls.items()}}
        for f in sim.firm_ids:           # no-roll moves always succeed
            for s in sc:
                if nm[f]["no_roll"]:
                    s["tags"][f] = "success"
        log["die_check_passed"] = not [v for v in log["die_check"][-1] if not v.startswith("DC mix")]
        log["dc_mix_result"] = {f: {"target": mx["success_like"],
                                    "got": sum(1 for s in sc if s["tags"].get(f) in SUCCESS_TAGS)}
                                for f, mx in mix.items()}
        for s in sc:
            if s["driver"] in ("rival_reaction", "outside_event"):
                self.recent_types.append((t, s["event_type"]))

        # mapper
        mv_map = {f: {"move": nm[f]["move_stripped"], "has_budget": nm[f]["budget_eur_m"] > 0} for f in sim.firm_ids}
        mp, mmeta = llm.call_json("dm_mapper", MAPPER_SYSTEM.format(firms=", ".join(sim.firm_ids)),
                                  mapper_user(mv_map, sc), make_mapper_validator(sc, sim.firm_ids),
                                  {"scenarios": []})   # fallback goes through the validator: every scenario gets no lines
        for s in sc:
            got = mp.get(s["scenario_id"], {"lines": [], "rejected": []})
            s["lines_llm"], s["rejected"] = got["lines"], list(got["rejected"])

        # price the aims the mapper found, with the rating set before the story
        aims = {f: self.aim_for(f, sc, nm[f]) for f in sim.firm_ids}
        move_info = self.price_moves(nm, sc, aims, ratings)
        for f, r in rolls.items():
            move_info[f]["roll"] = r
        for s in sc:
            s["effects"], s["lines"] = self.build_effects(t, s, nm, move_info)
        odds = {f: move_info[f]["odds"] for f in roll}
        priors = scenario_priors(sc, odds) if roll else {s["scenario_id"]: 1 / len(sc) for s in sc}
        for s in sc:
            s["code_prior"] = priors[s["scenario_id"]]
        ledger = self.ledger_checks(sc, nm, move_info)
        return {"normalised": nm, "scenarios": sc, "moves": move_info, "log": log, "ledger": ledger}

    def roll_outcomes(self, t, nm, roll, mix, src):
        """Each move's outcome before the story. "d20": the D&D check in code. "jev": the decision model's
        roll_outcomes(request) if it has one (returns {firm: outcome}); otherwise d20, with a note."""
        rolls = {f: roll_d20(self.roll_rng, mix[f]["level"], mix[f]["modifier_points"]) for f in roll}
        if src == "jev":
            dmodel = getattr(self.sim, "dm", None)
            fn = getattr(getattr(dmodel, "inner", dmodel), "roll_outcomes", None)
            req = {"round": t, "moves": {f: {"move": nm[f]["move_stripped"], "level": mix[f]["level"],
                                             "dc": mix[f]["dc"]} for f in roll}}
            try:
                if fn is None:
                    raise ValueError("decision model has no roll_outcomes()")
                got = fn(req)
                for f in roll:
                    if got.get(f) not in TAGS:
                        raise ValueError(f"bad outcome for {f}: {got.get(f)!r}")
                    rolls[f] = {**rolls[f], "outcome": got[f], "source": "jev"}
            except Exception as e:  # noqa: BLE001 - never stop the run
                for f in roll:
                    rolls[f]["note"] = f"jev unavailable ({type(e).__name__}: {str(e)[:120]}); used d20"
        return rolls

    def price_moves(self, nm, sc, aims=None, ratings=None):
        C, ratings = self.cfg, ratings or {}
        info = {}
        for f, mv in nm.items():
            B = mv["budget_eur_m"]
            rt = ratings.get(f)
            level = "no_roll" if mv["no_roll"] else (rt["level"] if rt else C["default_level"])
            mult = rt["m_final"] if rt else 1.0          # price multiplier on the list price (1 = yardstick)
            aim, src = aims[f] if aims else self.aim_for(f, sc, mv)
            aim_list_value = sum(self.ys.price(f, ln["input"], ln["size_pct"]) for ln in aim)
            u = uplift(level, C)
            L = aim_list_value * mult / u if aim_list_value > 0 else 0.0
            c = B / L if L > 0 else 0.0
            # The success scenario delivers V = min(aim, u*B/mult), so the odds are the chance of delivering that:
            # coverage for the odds is at least 1. An over-ambitious aim no longer drives odds to 0% while the
            # success still pays the full budget-limited allotment; ambition is the rater's DC.
            c_odds = max(c, 1.0) if L > 0 else c
            b_fin = min(B, C["coverage_cap"] * L) if L > 0 else B   # beyond the coverage cap neither term moves
            mod = stock_modifier(self.sim, f, [ln["input"] for ln in aim], C, b_fin)
            odds = band_odds(c_odds, mod["m"], level, C)
            V = min(aim_list_value, u * B / mult) if aim_list_value > 0 else 0.0   # list-value euros delivered
            info[f] = {"firm_id": f, "paraphrase": mv["move_stripped"], "level": level, "modifiers": mod,
                       "price_multiplier": mult, "rating": rt, "rater": (rt or {}).get("rater"),
                       "m": mod["m"], "budget_eur_m": B, "aim": aim, "aim_source": src,
                       "aim_list_value": aim_list_value, "u": u, "list_budget": L, "coverage": c, "coverage_for_odds": c_odds,
                       "allotment": V, "odds": odds, "headroom": mod["headroom"]}
        return info

    def aim_for(self, f, sc, mv):
        """The move's aim = funded lines for f in its clean-success scenario (the most ambitious one if several;
        success_with_cost if no clean success). Fallback: what the budget buys at list price (coverage 1)."""
        best = []
        for tag in SUCCESS_TAGS:
            cands = []
            for s in sc:
                if s["tags"].get(f) == tag:
                    lines = [ln for ln in s["lines_llm"] if ln["kind"] == "funded" and ln["firm_id"] == f]
                    if lines:
                        cands.append(lines)
            if cands:
                best = max(cands, key=lambda ls: sum(self.ys.price(f, ln["input"], ln["size_pct"]) for ln in ls))
                break
        best = _merge_lines(best)
        if best:
            return best, "mapper"
        if mv["budget_eur_m"] <= 0:
            return [], "none"
        inp = guess_input(mv["move"])
        u = uplift("no_roll" if mv["no_roll"] else self.cfg["default_level"], self.cfg)
        pct = _solve_pct(lambda p: self.ys.price(f, inp, p), u * mv["budget_eur_m"]) if inp else 0
        if not inp or pct <= 0:
            return [], "none"
        return [{"firm_id": f, "input": inp, "direction": "down" if inp in ("marginal_cost", "fixed_cost") else "up",
                 "size_pct": pct, "kind": "funded", "cause_quote": "code: budget at list price"}], "code_heuristic"

    def build_effects(self, t, s, nm, info):
        """Engine effects for one scenario: funded lines resized by code, cash bookings, external lines."""
        C, effects, lines = self.cfg, [], []
        for f in self.sim.firm_ids:
            mi, B = info[f], nm[f]["budget_eur_m"]
            tag = s["tags"].get(f, "success")
            if B <= 0:
                continue
            if mi["aim"]:          # an empty aim (e.g. a near-impossible move) delivers nothing, but is still paid
                total = delivered_eur(tag, mi["allotment"], B, C)
                share = total / mi["allotment"] if mi["allotment"] > 0 else 0.0
                for ln in mi["aim"]:
                    w = self.ys.price(f, ln["input"], ln["size_pct"]) / mi["aim_list_value"]
                    eur = mi["allotment"] * share * w
                    lines.append({**ln, "kind": "funded", "tag": tag, "share": share, "eur_m": eur})
                    effects.append({"target": "dm_funded", "op": "add", "value": eur, "firm_id": f,
                                    "market_id": "all", "input": ln["input"], "note": f"{tag}: {ln['cause_quote']}"[:200],
                                    "clipped": False, "effect_class": "individual",
                                    "pct_equiv": (-1 if ln["input"] in ("marginal_cost", "fixed_cost") else 1)
                                    * self.ys.pct_for(f, ln["input"], eur),   # signed: a cost cut is negative
                                    "lag_months": self.ys.lag(ln["input"])})
            spend = B
            if tag == "success_with_cost" and mi["aim"]:
                M = draw_overrun(self.rng, C, "plant" if all(ln["input"] == "capacity" for ln in mi["aim"]) else "novel")
                extra = max(0.0, M * min(mi["list_budget"], B) - B)
                s.setdefault("overrun", {})[f] = {"multiplier": M, "extra_eur_m": extra}
                spend += extra
            effects.append({"target": "dm_cash", "op": "add", "value": -spend, "firm_id": f, "market_id": "all",
                            "note": f"{f} move budget" + (" + overrun" if spend > B else ""), "clipped": False,
                            "effect_class": "individual"})
        # an "external" line whose quote names only the firm itself is a side effect of its own move (live runs:
        # "F1's moon base project fails" came back as external and was dropped by the collision rule)
        for ln in s["lines_llm"]:
            if ln["kind"] == "external" and not nm[ln["firm_id"]]["no_roll"] and ln["input"] != "wildcard":
                q = ln.get("cause_quote", "")
                named = set(re.findall(r"\bF\d+\b", q))
                own_words = {w for w in re.findall(r"[a-z]{4,}", nm[ln["firm_id"]]["move"].lower())} - _STOP
                about_own = (ln["firm_id"] in named or OWN_MOVE.search(q)
                             or own_words & set(re.findall(r"[a-z]{4,}", q.lower())))
                if named <= {ln["firm_id"]} and about_own:
                    ln["kind"], ln["reclassified"] = "side", "external line about the firm's own move"
        # side consequences of a firm's own move (roll-first): small, only for firms that made a roll move
        for ln in s["lines_llm"]:
            if ln["kind"] != "side":
                continue
            why = None
            if s["driver"] == "none":
                why = "quiet scenario has no side effects"
            elif nm[ln["firm_id"]]["no_roll"]:
                why = "side effects only follow a firm's own roll move"
            elif ln["input"] not in C["external_targets"] + ["customer_base"]:
                why = "side input not allowed"
            elif ln["direction"] == "down" and not C.get("side_downside", True):
                why = "dm.side_downside is off: only lucky side gains count"
            if why:
                s["rejected"].append({"line": ln, "reason": why})
                continue
            good = improving(ln["input"], ln["direction"])
            cls = "serendipity" if good else "side_cost"
            cap = C.get("serendipity_max_pct", 2) if good else C.get("side_cost_max_pct", 5)
            pct = min(ln["size_pct"], cap)
            sign = 1 if ln["direction"] == "up" else -1
            effects.append({"target": ln["input"], "op": "mul", "value": 1 + sign * pct / 100,
                            "firm_id": ln["firm_id"], "market_id": "all",
                            "note": f"{cls}: {ln['cause_quote'] or s['cause']}"[:200], "clipped": pct < ln["size_pct"],
                            "effect_class": cls})
            lines.append({**ln, "size_pct": pct, "effect_class": cls})
        # external lines from the mapper (quiet scenario: none)
        for ln in s["lines_llm"]:
            if ln["kind"] != "external":
                continue
            if s["driver"] == "none":
                s["rejected"].append({"line": ln, "reason": "quiet scenario has no external effects"})
                continue
            if self.events_on and s["driver"] == "outside_event":
                s["rejected"].append({"line": ln, "reason": "outside effects come only from the event pool"})
                continue
            if ln["input"] not in C["external_targets"] + ["customer_base"]:
                s["rejected"].append({"line": ln, "reason": "external input not allowed"})
                continue
            rule = C.get("external_rule", "collision")
            cls = "interaction"
            serendip = (C.get("outcome_source", "scenarios") in ("d20", "jev") and ln["direction"] == "up"
                        and not nm[ln["firm_id"]]["no_roll"] and ln["input"] != "wildcard")
            if rule == "collision" and serendip and ln["firm_id"] not in getattr(self, "round_collisions", {}).get(
                    ln["input"], []):
                cls = "serendipity"      # a small lucky side consequence of the firm's own move
            elif rule == "pool_only":
                s["rejected"].append({"line": ln, "reason": "external_rule pool_only: only moves and pool events move numbers"})
                continue
            if rule == "collision" and cls != "serendipity":   # only firms whose moves chased the same input
                grp = getattr(self, "round_collisions", {}).get(ln["input"], [])
                if ln["firm_id"] not in grp:
                    s["rejected"].append({"line": ln, "reason": "external_rule collision: no colliding move on "
                                                               f"{ln['input']} by {ln['firm_id']} this month"})
                    continue
            cap = (C.get("serendipity_max_pct", 2) if cls == "serendipity" else
                   C.get("collision_max_pct", 5) if rule == "collision" else C["external_max_pct"])
            pct = min(ln["size_pct"], cap)
            sign = 1 if ln["direction"] == "up" else -1
            if ln["input"] == "wildcard":
                rev = self.sim.cfg["base_firm"]["equipment_revenue_per_month"]
                amt = sign * min(pct / 100 * rev, self.sim.cfg["strategy"]["limits"]["wildcard_abs_max_months_revenue"] * rev)
                effects.append({"target": "wildcard", "op": "add", "value": amt, "firm_id": ln["firm_id"],
                                "market_id": "all", "note": f"{cls}: {ln['cause_quote'] or s['cause']}"[:200],
                                "clipped": pct < ln["size_pct"], "effect_class": cls})
            else:
                effects.append({"target": ln["input"], "op": "mul", "value": 1 + sign * pct / 100,
                                "firm_id": ln["firm_id"], "market_id": "all",
                                "note": f"{cls}: {ln['cause_quote'] or s['cause']}"[:200], "clipped": pct < ln["size_pct"],
                                "effect_class": cls})
            lines.append({**ln, "size_pct": pct, "effect_class": cls})
        return effects, lines

    def rate(self, t, nm, aims):
        """Rater LLM call (blind: labels, paraphrases, no budgets), then code bounds each multiplier."""
        from .yardstick import LEVEL_D
        firms = [f for f in self.sim.firm_ids if not nm[f]["no_roll"]]
        if not firms:
            return {}
        order = list(self.rate_rng.permutation(firms))
        labels = {f: "ABCDEFGHIJ"[i] for i, f in enumerate(order)}
        items = {}
        for f in order:
            aim = aims[f]
            items[labels[f]] = {"move": nm[f]["move_stripped"], "aim": aim,
                                "similar": sum(1 for g in firms if g != f and aims[g] and aims[f]
                                               and aims[g][0]["input"] == aims[f][0]["input"]),
                                "precedents": self.book.retrieve(nm[f]["move_stripped"], aim, t)}
        lab = [labels[f] for f in order]
        fb = {k: {"level": self.cfg["default_level"], "multiplier": 1.0, "decision": "novel", "precedent_id": None,
                  "feature": "none", "reason": "fallback"} for k in lab}
        got, meta = self.rate_with_decision_model(items, lab) if self.cfg.get("rater_source") == "decision_model" \
            else (None, None)
        if got is None:   # LLM rater: the default, and the fallback when the decision model fails
            got, meta = self.sim.llm.call_json("dm_rater", rater_system(), rater_user(items), make_rater_validator(lab),
                                               fb)
            meta = {**meta, "rater": "llm", **({"rater_note": self.rater_note} if self.rater_note else {})}
        self.rater_note = None
        d0 = LEVEL_D[self.cfg["default_level"]]
        out, recheck = {}, []
        for f in order:
            k, r, it = labels[f], got[labels[f]], items[labels[f]]
            shift = abs(LEVEL_D[r["level"]] - d0) * self.cfg["ladder_step_logit"]
            m_final, audit = pcombine(r["multiplier"], r["decision"], it["precedents"], shift)
            rec = {"round": t, "move": it["move"], "tokens": tokens(it["move"]), "signs": signs_of(it["aim"]),
                   "level": r["level"], "m_llm": r["multiplier"], "m_final": m_final, "decision": audit["decision"],
                   "precedent_id": r["precedent_id"], "feature": r["feature"], "reason": r["reason"],
                   "outcome": None, "status": "active", "firm_id_hidden": f,
                   "fallback": bool(meta.get("fallback"))}
            pid = self.book.add(rec) if not meta.get("fallback") else None
            out[f] = {**r, "label": k, "m_final": m_final, "audit": audit, "pid": pid,
                      "precedents_shown": [p["pid"] for p in it["precedents"]]}
            out[f]["rater"] = meta.get("rater", "llm")
            if meta.get("rater_note"):
                out[f]["rater_note"] = meta["rater_note"]
            if pid and meta.get("rater") == "llm" and self.rate_rng.random() < P("blind_reprice_share"):
                recheck.append(f)
        if recheck:   # blind re-price without precedents before the ruling counts as case law
            sub = {labels[f]: {**items[labels[f]], "precedents": []} for f in recheck}
            lab2 = [labels[f] for f in recheck]
            g2, m2 = self.sim.llm.call_json("dm_rater", rater_system(), rater_user(sub), make_rater_validator(lab2),
                                            {k: fb[k] for k in lab2})
            for f in recheck:
                if m2.get("fallback"):
                    continue
                dev = abs(math.log(g2[labels[f]]["multiplier"]) - math.log(out[f]["multiplier"]))
                ok = dev <= P("follow_tolerance_log")
                for rr in self.book.records:
                    if rr["pid"] == out[f]["pid"]:
                        rr["status"] = "active" if ok else "unverified"
                        rr["blind_recheck"] = {"multiplier": g2[labels[f]]["multiplier"], "log_dev": dev}
                out[f]["blind_recheck"] = {"multiplier": g2[labels[f]]["multiplier"], "log_dev": dev, "kept": ok}
        self.ratings_log.append({"round": t, "ratings": {f: {k: v for k, v in o.items()} for f, o in out.items()}})
        return out

    def rate_with_decision_model(self, items, labels):
        """dm.rater_source "decision_model": the decision model's rate_moves(request) sets each move's level and
        multiplier. Blind like the LLM rater (labels, paraphrases, no firm names or budgets); it does not see
        precedents, so every ruling is "novel". Returns (None, None) on any failure, so the LLM rater runs."""
        dmodel = getattr(self.sim, "dm", None)
        fn = getattr(getattr(dmodel, "inner", dmodel), "rate_moves", None)
        req = {"moves": {k: {"move": items[k]["move"],
                             "aims_at": [f"{ln['input']} {ln['direction']}" for ln in items[k]["aim"]] or ["unclear"],
                             "similar": items[k].get("similar", 0)} for k in labels},
               "levels": list(RATER_LEVELS), "dc_table": dict(P("dc_table")), "multipliers": list(P("rater_menu"))}
        try:
            if fn is None:
                raise ValueError("decision model has no rate_moves()")
            t0 = time.perf_counter()
            res = fn(req)
            secs = time.perf_counter() - t0
            got = {}
            for k in labels:
                r = res.get(k) or {}
                if r.get("level") not in RATER_LEVELS:
                    raise ValueError(f"bad level for {k}: {r.get('level')!r}")
                m = min(P("rater_menu"), key=lambda v: abs(v - float(r.get("multiplier", 1.0))))
                got[k] = {"level": r["level"], "multiplier": m, "decision": "novel", "precedent_id": None,
                          "feature": "none", "dc_expected": r.get("dc_expected"),
                          "reason": f"decision model: expected DC {r.get('dc_expected')}"}
            meta = {"rater": "decision_model", "seconds": round(secs, 2), **(res.get("_meta") or {})}
            return got, meta
        except Exception as e:  # noqa: BLE001 - never stop the run
            self.rater_note = f"decision model rater unavailable ({type(e).__name__}: {str(e)[:120]}); used LLM rater"
            return None, None

    def record_outcomes(self, t, chosen, move_info, scenarios):
        """Write the drawn tag into each firm's precedent, so later rulings see how similar moves went."""
        sc = next((s for s in scenarios if s["scenario_id"] == chosen), None)
        if not self.book or not sc:
            return
        for f, mi in move_info.items():
            rt = mi.get("rating")
            if rt and rt.get("pid"):
                self.book.set_outcome(rt["pid"], sc.get("tags", {}).get(f))

    def ledger_checks(self, sc, nm, info):
        """Spec criterion 2: funded effects equal allotments x band share; quiet scenario has no external
        effects; nothing touches prices, growth or market size; units valid."""
        res = []
        for s in sc:
            errs = []
            for f in self.sim.firm_ids:
                got = sum(e["value"] for e in s["effects"] if e["target"] == "dm_funded" and e["firm_id"] == f)
                want = delivered_eur(s["tags"].get(f, "success"), info[f]["allotment"], nm[f]["budget_eur_m"], self.cfg) \
                    if nm[f]["budget_eur_m"] > 0 and info[f]["aim"] else 0.0
                if abs(got - want) > 1e-9 * max(1.0, want):
                    errs.append(f"{f}: funded {got:.4f} != allotment share {want:.4f}")
            if (s["driver"] == "none" or (self.events_on and s["driver"] == "outside_event")) and \
                    any(e["target"] not in ("dm_funded", "dm_cash") for e in s["effects"]):
                errs.append("quiet scenario has external effects")
            for e in s["effects"]:
                if e["target"] in ("expenditure", "growth_pct_yr", "outside_option_weight", "tariff_pct"):
                    errs.append(f"touches {e['target']}")
                if not np.isfinite(e["value"]):
                    errs.append("non-finite value")
                if e["target"] == "dm_funded" and e["value"] < 0:
                    errs.append("negative funded effect")
            res.append({"scenario_id": s["scenario_id"], "ok": not errs, "errors": errs})
        return res


def _merge_lines(lines):
    """One line per (input): a scenario that says '+5% appeal' twice aims at +5%, not +10%."""
    out = {}
    for ln in lines:
        k = ln["input"]
        if k not in out or ln["size_pct"] > out[k]["size_pct"]:
            out[k] = ln
    return list(out.values())


def _solve_pct(price_fn, eur, hi=200.0):
    lo = 0.0
    if eur <= 0:
        return 0.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if price_fn(mid) < eur:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


_GUESS = [("appeal", r"r&d|research|develop|innovat|product(?!ion)|design|engineer|technolog|prototype"),
          ("capacity", r"capacity|plant|factory|production line|expand production|manufactur|debottleneck"),
          ("customer_base", r"marketing|campaign|sales|customer|service|brand|loyalty|advertis"),
          ("market_access", r"distribut|region|countr|office|export|partner|channel|new market|dealer"),
          ("marginal_cost", r"cost|efficien|lean|automat|restructur|procure|supplier"),
          ("fixed_cost", r"overhead|headcount|admin")]


def guess_input(text):
    t = text.lower()
    for inp, pat in _GUESS:
        if re.search(pat, t):
            return inp
    return None


# ------------------------------------------------------------------ mock LLM for DM roles
def mock_dm(role, user, seed=0):
    if role.startswith("firm"):
        fid = role.split(":")[1]
        opts = [(f"{fid} invests in new capacity at its main plant.", 20),
                (f"{fid} funds R&D for a next-generation separator.", 20),
                (f"{fid} runs a sales and service push with key accounts.", 8),
                (f"{fid} holds course this month.", 0)]
        k = zlib.crc32((role + user).encode()) ^ int(seed)
        m, b = opts[k % len(opts)]
        return {"move": m, "budget_eur_m": b, "rationale": "mock"}
    if role == "dm_narrator":
        # the roll list is in the system prompt; the mock reads it from the moves view instead
        d = json.loads(user.split("\n", 1)[1].split("\n\nYour previous")[0])
        firms = [f for f, v in d["moves"].items() if v["needs_roll"]]
        sc = [{"cause": "Nothing new happens.", "driver": "none", "event_type": "none",
               "tags": {f: "success" for f in firms}, "mechanism": "Plans proceed.",
               "narrative": "A quiet month; plans proceed.", "title": "Quiet month"}]
        for f in firms:
            sc.append({"cause": f"{f}'s project team loses two engineers.", "driver": "moves", "event_type": "labour",
                       "tags": {g: ("failure" if g == f else "success") for g in firms},
                       "mechanism": f"{f} cannot staff the project.", "narrative": f"{f}'s project stalls.",
                       "title": f"{f} project stalls"})
        sc.append({"cause": "A port strike delays components.", "driver": "outside_event", "event_type": "logistics",
                   "tags": {f: "success_with_cost" for f in firms}, "mechanism": "Late parts.",
                   "narrative": "Projects finish late and over budget.", "tail": "negative", "title": "Port strike"})
        return {"scenarios": sc[:6]}
    if role == "dm_rater":
        return mock_rater(user)
    if role == "dm_mapper":
        moves = json.loads(user.split("Moves:\n", 1)[1].split("\n\nScenarios:\n")[0])
        scen = json.loads(user.split("\n\nScenarios:\n", 1)[1])
        out = []
        for s in scen:
            lines = []
            for f, tag in s["tags"].items():
                if tag in SUCCESS_TAGS and moves.get(f, {}).get("has_budget"):
                    inp = guess_input(moves[f]["move"]) or "customer_base"
                    lines.append({"firm_id": f, "input": inp, "direction": "down" if inp in ("marginal_cost", "fixed_cost") else "up",
                                  "size_pct": 5, "kind": "funded", "cause_quote": "mock"})
            if s["driver"] == "moves":
                for f, tag in s["tags"].items():
                    if tag == "failure":
                        lines.append({"firm_id": f, "input": "customer_base", "direction": "down", "size_pct": 2,
                                      "kind": "side", "cause_quote": "mock: the failure is public"})
            if s["driver"] == "outside_event":
                lines.append({"firm_id": list(moves)[0], "input": "capacity", "direction": "down", "size_pct": 2,
                              "kind": "external", "cause_quote": "port strike"})
            out.append({"scenario_id": s["scenario_id"], "lines": lines})
        return {"scenarios": out}
    raise ValueError(role)
