# Should we train our firms with RL?

Nov 28, 2026 · @Tuomas

**Verdict: worth doing, but after the hackathon, and in two steps.** RL can be done here: the sim already produces a clean reward (each firm's discounted profit from the price solver and cash ledger), and an episode costs well under a cent in judge calls. Step 1 is a classic RL agent with a fixed menu of moves, run on code-only effects. It takes about a day, needs no GPU, and finds holes in our rulebook before anyone else does, so it is worth starting during the hackathon if a half day is free. Step 2 is RL fine-tuning of a small open LLM firm against sim profit, which takes about 1-2 weeks and one rented GPU. It is worth doing only once code owns money and odds, the rater differs from the firms' models, and bankruptcy is in the reward. Without those, RL mostly learns to flatter the judge. Within the hackathon, the same insight costs an hour: a red-team firm prompted to cheat.

Companion to [Gaming, calibration, borrowing and RL](https://claude.ai/artifact/TYLU8nnrSojVPEwrCCRrCw), which has the full exploit table and the borrowing rules. Labels: **\[lit\]** published result I opened, **\[lit, not opened\]** found by search only, **\[run\]** our logs, **\[est\]** my estimate.

## Could it be done?

Yes. RL needs an agent that acts, an environment that responds and a number to maximise, and the sim already has all three.

- **Agent:** a firm. Each month it writes a move and a budget. Prices are not the agent's job: the code's Bertrand-Nash solver sets them, so RL would train strategy, not pricing.
- **Environment:** one month of the sim. Scenario generator, rater and effect mapper (LLMs), code odds and effect sizes, the decision model or its fallback, then the Nash solver and stock updates.
- **Reward:** the firm's discounted profit, already computed in code (8% a year by default), plus the 36-month preview value at the end of an episode. This is a verifiable reward from the market model, not a judge's opinion, which is what makes RL realistic here.
- **Episode:** 12-36 monthly rounds with 3 firms. Self-play is natural: the rivals are copies of the same policy or frozen earlier versions.

Two things make it harder than a textbook game. The environment is noisy and partly made of LLMs, so each episode is slow (sequential judge calls) and the reward is noisy. And the action space is free text, so for an LLM policy the "action" is a paragraph. Both are manageable, as the routes below show.

## How: three routes

|  | A. Classic RL on code-only effects | B. In-context "RL-lite" | C. RL fine-tuning of an LLM firm |
| --- | --- | --- | --- |
| Agent | Small neural or tabular policy | Existing firm LLM, unchanged weights | Small open LLM (Qwen3-4B class) with LoRA adapters |
| Action | Fixed menu: R&D, capacity, marketing at 3 sizes each, borrow, hold | Free-text move | Free-text move plus budget |
| Environment | Sim with LLMs switched off: list prices, band odds, a fixed difficulty per menu item | Full sim | Full sim, judges frozen |
| Learning | PPO or Q-learning | Ledger of past rounds plus a memo the firm rewrites every 3 rounds ([Reflexion](https://arxiv.org/abs/2303.11366) \[lit, not opened\]); optionally best-of-5 moves ranked by the code preview | GRPO, self-play against frozen earlier versions |
| Reward | Discounted profit, default penalty | None trained; the firm reads its own results | Discounted profit plus terminal 36-month value, default penalty, KL to the base model |
| Tooling | Gymnasium wrapper around the engine; Stable-Baselines3 PPO | Prompt and ledger code only | TRL or Unsloth GRPO; vLLM for rollouts; OpenRouter for judges |
| Hardware | Laptop CPU | None | One 24-80 GB GPU (rented) |
| What it answers | Can a simple optimiser beat the rulebook? What is a "rational" strategy? | Do firms adapt and diverge across rounds? | Do trained firms find better strategies than prompted ones, or exploits? |

Route A comes first because it tests the code layer cheaply. Specification-gaming lists are mostly RL agents finding bugs their designers missed ([Krakovna et al. 2020](https://deepmind.google/discover/blog/specification-gaming-the-flip-side-of-ai-ingenuity/)) \[lit, not opened\]. If a menu agent can earn more per euro than the list price promises, or profit by borrowing to the limit and defaulting, we want to know before an LLM finds it.

Route C is the real research project. The closest published analogue: a Qwen3-30B-A3B buyer trained with GRPO on a verifiable surplus reward beat a frontier model on surplus in price negotiation, 0.77 against 0.40, and passed through clear phases from greed to deadlock to persuasion ([arXiv 2604.09855](https://arxiv.org/abs/2604.09855)) \[lit\]. Self-play on simple games lifted Qwen3 base models about 10 points on reasoning benchmarks ([SPIRAL](https://arxiv.org/abs/2506.24119)) \[lit\]. Our setting differs in one important way: part of our environment is an LLM judge, which RL can learn to flatter.

## Benefits

1. **A stress test of the rulebook (A).** An optimiser is the best bug-finder for prices, odds, debt and bankruptcy rules. This protects every later result, RL or not.
2. **A rational benchmark (A).** A menu policy that maximises profit gives a yardstick: are the LLM firms too timid, too bold, or about right? Our Sonnet firms spent only EUR 8-25M a month and sat on over EUR 115M of cash \[run\], so this question is live.
3. **Firms that learn (B, C).** Prompted firms forget history and converge on safe moves (CEO-Bench, cited in the prompt report). Trained or ledger-fed firms should diverge and behave more like real competitors with different strategies.
4. **Emergent strategy as a result (C).** Watching what a profit-trained firm discovers (pre-emptive capacity, R&D races, aggressive borrowing) is interesting in itself and is the kind of result economists study, for example algorithmic pricing that learns to collude ([Calvano et al. 2020](https://www.aeaweb.org/doi/10.1257/aer.20190623)) \[lit, not opened\].
5. **Pitch value.** "We attacked our own referee with an optimiser" is a strong, honest claim for a hackathon. "We trained firms with RL" is stronger only if the training is sound.

## Risks and their defences

The main risk is that RL optimises the referee, not the business. Optimising against a learned reward first raises the true objective, then lowers it ([Gao et al.](https://arxiv.org/abs/2210.10760)) \[lit\]. When small Qwen3 models were trained by self-play against an LLM judge without reference answers, the judge's pass rate rose from 0.72 to 0.94 while true accuracy stayed flat at about 0.21 ([arXiv 2607.05904](https://arxiv.org/pdf/2607.05904), single-author preprint) \[lit\]. Trivial openers fooled some open-weight judges up to about 70-80% of the time ([One token to fool](https://arxiv.org/abs/2507.08794)) \[lit\]. Our rater is that kind of judge.

| Risk | What it looks like here | Defence |
| --- | --- | --- |
| Judge flattery | Moves worded to land in an easier difficulty band | Reward only from the market; code makes expected effect per euro equal in every band, so wording moves variance, not value; neutral paraphrase before rating; the rater commits to its rating before seeing the rationale |
| Judge overfitting | Gains against the training rater that vanish with another | Train against rater A, evaluate against rater B from another model family; stop when the gap grows |
| Rulebook exploits | Cheap effects, salami-sliced moves, free hits on rivals | Route A first; the code guards in the companion doc |
| Risk shifting near default | Borrow to the limit and gamble, since owners keep the upside (Jensen & Meckling 1976 \[UNVERIFIED\]) | Default penalty in the reward; priced credit spread; covenant |
| Collusion | Firms coordinate through public moves | Prices are set by the Nash solver, so price collusion is ruled out; log move correlation |
| Noisy, slow reward | Sequential LLM calls per round; one sampled scenario per round | Many short episodes; cache judge calls for repeated states; variance-reducing baselines (GRPO groups) |
| Overclaiming | A trained policy presented as realistic firm behaviour | Report against the menu benchmark and the no-move baseline; read sample transcripts |
| Cost and time overrun | GPU hours, debugging the loop | Stage gates below; stop after stage C1 if no gain over the prompted firm |

## How long it would take

All figures are my estimates for one developer with Claude Code, unless marked \[run\]. Every route assumes the list-price yardstick from the pricing report already exists, since without it there is nothing sound to optimise against.

| Route and stage | Work | Time | Money |
| --- | --- | --- | --- |
| B. Ledger plus memo | Code-written ledger, memo prompt, 2 test runs | 2-4 hours | Cents |
| Red-team firm (not RL, same insight) | Adversarial prompt, 20 rounds vs an honest twin | About 1 hour | Cents |
| A. Menu agent | Gymnasium wrapper, menu and code-only effects, PPO training in minutes, analysis | 0.5-1 day | None (laptop) |
| C0. Infrastructure | Environment wrapper with LLM judges, vLLM rollouts, logging, judge-call cache | 2-3 days | Small |
| C1. Pilot | Qwen3-4B class, LoRA, a few hundred episodes; check reward rises and the held-out-rater gap stays flat | 1-2 days | GPU about USD 20-50 |
| C2. Full run | Thousands of 12-round episodes in self-play | 3-5 days | Judges about USD 36 per 10,000 episodes with mistral-nemo (USD 0.0003 a round \[run\]), up to about 10x with a stronger rater; GPU about USD 100-300 |
| C3. Evaluation | Against the menu benchmark, the prompted firm and the no-move baseline; transcript audit | 1-2 days | Small |

Route C totals about 1.5-2 weeks and a few hundred dollars. The binding constraint is wall-clock, not money: a 12-round episode makes about 30-40 judge calls in sequence, so throughput depends on running many episodes in parallel. GPU prices are rough and were not checked.

## Verdict: worth it, and when

| When | Do | Why |
| --- | --- | --- |
| Hackathon, now | Red-team firm; ledger plus memo (B) | An hour or two each; covers most of RL's insight without training |
| Hackathon, if a half day is free | Menu agent (A) | Finds rulebook holes and gives a rational benchmark; good pitch line |
| After the hackathon, once the gates hold | RL fine-tuning (C), staged C0 to C3 | Real research value, but only with sound referee rules |
| Not planned | RL price agents replacing the Nash solver | Off-design; known collusion result, a separate demo at most |

**Gates before route C:** code sizes every funded effect at list price; the equal-value-per-euro test passes; the rater is separate, works on a paraphrase and comes from another model family than the policy; credit, covenant and default rules exist and are in the reward; the menu agent (A) finds no profitable exploit.

**Stop rule:** after the C1 pilot, continue only if the trained firm beats the prompted firm on profit against the held-out rater, and the gap between training and held-out raters stays small. Otherwise the gain is judge flattery, and the result to report is that our referee needs work.

## Sources

Opened: [Gao et al., reward model overoptimization](https://arxiv.org/abs/2210.10760); [More convincing, not more correct (arXiv 2607.05904)](https://arxiv.org/pdf/2607.05904); [One token to fool LLM-as-a-judge](https://arxiv.org/abs/2507.08794); [RLVR negotiation (arXiv 2604.09855)](https://arxiv.org/abs/2604.09855); [SPIRAL](https://arxiv.org/abs/2506.24119); [Pan et al. 2024, in-context reward hacking](https://arxiv.org/abs/2402.06627); [Fish et al., LLM collusion](https://arxiv.org/abs/2404.00806).

Found by search, not opened: [Calvano et al. 2020](https://www.aeaweb.org/doi/10.1257/aer.20190623); [Krakovna et al. 2020](https://deepmind.google/discover/blog/specification-gaming-the-flip-side-of-ai-ingenuity/); [Reflexion](https://arxiv.org/abs/2303.11366); [Unsloth RL guide](https://unsloth.ai/docs/get-started/reinforcement-learning-rl-guide).

Our runs: `runs/live_3rounds`, `runs/sonnet_3rounds`, `docs/llm-run-review.md`. Earlier reports: Pricing strategic moves and stocks; Prompt engineering for simulation LLMs.
