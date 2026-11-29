# Persona backend experiment

Two ordinary months precede a persona change at month 3: Rocket Man pursues a
Moon base, The Gekko pursues an airline acquisition, and The Scrooge pursues
higher prices through pricing power. Market rules still determine prices;
ambitions do not create free assets, financing, or a completed Moon base.

From the repository root, test plumbing without paid models:

```bash
python -m experiments.persona_run --mock --rounds 3 --output /tmp/persona-smoke
```

On a CUDA host with 24 GB VRAM and compatible PyTorch:

```bash
pip install -r sim-backend/requirements.txt -r cuda_inference/requirements.txt
python -m cuda_inference.server
# Another terminal, with OPENROUTER_API_KEY or sim-backend/.openrouter_key:
python -m experiments.persona_run --rounds 12 --output experiment_results
# Extend after completion without resetting the cumulative request reservation:
python -m experiments.persona_run --resume --rounds 18 --output experiment_results
```

The CUDA service loads BF16 Qwen3-8B at the exact encoder revision and the native
paired PyTorch head/LoRA from Project CALM commit
`9876d863e3937d25a753b920a8fcaa4d18de6c2a`. It uses SDPA, final-token L2 pooling,
the bundle's C|CQA serialization, and an exact-text embedding LRU. It does not
implement the Mac engine's KV-prefix or projected-vector caches. It binds to
loopback. Tiny CPU tests validate serialization, caching and candidate ordering;
real checkpoint performance must be checked on the GPU.

CALM sees a deliberately compact view of current cash, inputs, profit, prices,
shares and external conditions. Lifetime NPV, histories, duplicated profit
breakdowns and parameter descriptions are omitted to fit its 1536-token training
limit. Oversized inputs are rejected, never silently truncated. This experimental
input view differs from the ordinary bridge. CALM scores are candidate-relative
preferences, not calibrated market probabilities.

The agents and DM use Gemini 2.5 Flash Lite via OpenRouter. Requests reserve at
most $0.50 of worst-case costs, including retries, using verified rates of
$0.10/M input and $0.40/M output tokens. Recheck pricing before each deployment.
A fallback stops the experiment. The rental has a separate local shutdown
watchdog and is destroyed after results are copied back. Do not modify rentals
belonging to other work.

Outputs include timeline.json, accounting.json, and simulator logs, checkpoint,
exported JSON/CSVs and an HTML report under personas/export/. Keys are excluded
from source archives, exported configs, and checkpoints.

## Vireon decision review and timeline exports

With the CUDA service running, evaluate the supplied case ZIP independently:

```bash
python -m experiments.vireon_case --zip /path/to/Vireon-mock-data.zip --prepare-only
python -m experiments.vireon_case --zip /path/to/Vireon-mock-data.zip
# After the 18-month persona run:
python -m experiments.timelines
python -m experiments.build_reports
```

The case review computes CSV arithmetic, evaluates 10 policy options in two
conditional stages, and adds a tariff-relief stress for the three growth options
(13 conditions, 26 stages). These are scenario narratives scored by CALM, not a
quantitative rollout of the three-firm game. Relative scores are not comparable
across actions and do not establish policy utility or calibrated probabilities.
The case study's recommendations use source arithmetic, operational constraints,
and explicit management judgment. Discount response, investment response,
remaining assembly work and US assembly qualification remain unknown.

The report builder uses this workspace's supplied ZIP filename and saved output
folders. It writes case-study.html, recommendations.json, source CSVs, and
54 persona-month events plus phase summaries in JSON/CSV. Records distinguish
attempted moves, routine actions that bypass rolls, realized move tags and cash.
The persona simulation and the ZIP decision review are separate experiments.
