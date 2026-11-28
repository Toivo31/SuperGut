"""Render a run's LLM calls as one readable Markdown file: the prompts once, then per round every call's
input, raw reply, parsed output, and what the simulation did with it.
Usage: python tools/render_llm_log.py runs/<run_id> [out.md]"""
import json
import pathlib
import sys


def block(text, lang=""):
    return f"```{lang}\n{text.rstrip()}\n```\n"


def main(run_dir, out=None):
    run = pathlib.Path(run_dir)
    files = sorted(run.glob("llm_calls_round_*.json"))
    rounds = [json.loads(f.read_text()) for f in files]
    recs = [json.loads((run / f.name.replace("llm_calls_", "")).read_text()) for f in files]
    summ = json.loads((run / "summary.json").read_text()) if (run / "summary.json").exists() else {}
    L = [f"# LLM call log: run `{run.name}`\n",
         f"{len(rounds)} rounds, {summ.get('llm_calls', '?')} LLM calls, {summ.get('llm_fallbacks', '?')} fallbacks, "
         f"total cost {summ.get('llm_cost_usd', 0):.5f} USD. Each round runs five calls in order: three firm "
         "strategists (in parallel), the scenario generator, the effect evaluator. Probabilities then come from the "
         "decision model (here the uniform stub) and one scenario is sampled and applied.\n",
         "## The prompts (system messages)\n",
         "The system prompts are the same every round (only the firm id changes for firms), so they are shown once.\n"]
    seen = set()
    for c in rounds[0]:
        key = c["role"].split(":")[0]
        if key in seen:
            continue
        seen.add(key)
        L += [f"### {key}\n", block(c["system"])]
    for rec, calls in zip(recs, rounds):
        t = rec["round"]
        L += [f"## Round {t}\n"]
        for c in calls:
            L += [f"### {c['role']}\n",
                  f"Model `{c['model']}`, {c['prompt_tokens']} prompt + {c['completion_tokens']} completion tokens, "
                  f"{c['cost_usd']:.6f} USD, attempts {c['attempts']}, "
                  f"{'FALLBACK used: ' + c.get('error', '') if c['fallback'] else 'valid reply'}.\n",
                  "<details><summary>Input (user message)</summary>\n\n", block(c["user"], "json"), "</details>\n\n",
                  "**Raw reply**\n\n", block(c.get("raw", "(mock)"), "json"),
                  "**Parsed and validated output**\n\n", block(json.dumps(c.get("parsed"), indent=1), "json")]
        L += ["### What the simulation did with it\n",
              f"Decision-model probabilities: `{json.dumps(rec['probabilities'])}`. "
              f"Chosen scenario: **{rec['chosen_scenario']}**.\n",
              "Applied effects (take hold next round):\n", block(json.dumps(rec["applied"], indent=1), "json"),
              "Prices and shares this round: " + ", ".join(
                  f"{f} p={rec['markets']['M1']['prices'][i]:.4f} s={rec['markets']['M1']['shares'][i]:.4f}"
                  for i, f in enumerate(rec["moves"])) + "\n"]
    text = "\n".join(L)
    out = out or run / "llm_call_log.md"
    pathlib.Path(out).write_text(text)
    print(f"wrote {out} ({len(text) // 1024} KB)")


if __name__ == "__main__":
    main(*sys.argv[1:])
