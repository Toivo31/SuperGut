# Project CALM: inference and weight handoff

Project CALM is the public name for our experimental 30M candidate-scoring head
with a Qwen3-8B encoder. Model repository: **[Toivo31/Project-CALM](https://huggingface.co/Toivo31/Project-CALM)**.
The current public release default is `broad-step400`, an intermediate broad
training LoRA/head pair using `C|CQA`, with a 1536-token limit. The release pointer
can change as completed weights are published. `fetch-public` without `--model`
resolves `release.json` at one Hub commit and fetches that exact default pair.
Use an explicit `--model` and `--revision` for a reproducible older release when
its artifacts are available at that revision. The earlier base/ANLI examples in
this handoff describe the architecture and paired import protocol; they do not
indicate that those retired bundles remain in the current public snapshot.

The engine is MLX for Apple Silicon; defaults target an M4 Air with 24 GB unified
memory. Qwen3-8B uses affine 4-bit/group-64 quantization; the head stays FP32.
The weights published here contain the small head and optional adapters, not a
second copy of the 8B encoder. The exact encoder revision is
`b968826d9c46dd6066d109eabc6255188de91218`.

## Run the service

From the repository root on the Mac:

```bash
python3 -m venv .venv-calm
source .venv-calm/bin/activate
pip install -r mac_inference/requirements-mac.txt
python -m mac_inference fetch-public --output bundles/calm
python -m mac_inference prepare-encoder --output models/qwen3-8b-int4
python -m mac_inference serve \
  --encoder models/qwen3-8b-int4 --bundle bundles/calm \
  --bundles-dir bundles --prefix-mode on
```

The download needs no HF token. It resolves one Hub commit and verifies the
manifest identity and all file SHA256s before exposing the bundle directory.
For reproduction, add `--revision HF_COMMIT_SHA` to `fetch-public`.
The one-time base download is about 16 GB before conversion. Keep room for its
cache and the converted encoder. Actual M4 latency and conversion peak memory
have not been measured; use the benchmark below. Runtime requires Python 3.11+.

```bash
curl http://127.0.0.1:8765/predict \
  -H 'Content-Type: application/json' \
  -d '{"context":"A person is walking.","questions":[{"question":"Which description fits?","choices":["Someone is moving.","Nobody is moving."]}]}'
```

Ordered scores live in `probabilities[question_index][choice_index]`, with logits,
selected indices, active `bundle_id`, timing and cache counters alongside them.
Softmax is relative to the supplied candidate set; it is not calibrated confidence.

## Plug into SuperGut

The opt-in bridge is
`sim-backend/examples/decision_model/project_calm.py`. It calls the running
service and maps scores back to the original scenario IDs. It does not load MLX
inside the simulator. Start the service above, then in a second terminal:

```bash
cd sim-backend
python run.py --mock --rounds 3 \
  --decision python:examples.decision_model.project_calm:ProjectCALM
```

`PROJECT_CALM_URL` overrides `http://127.0.0.1:8765/predict`. The bridge sends stable
state, strategic move text and horizon as context, and descriptive scenario text
as choices. It excludes code priors, outcome effects, impact previews, scenario
IDs, and rationale/source metadata from model input. The existing simulation
fallback handles service failures and inputs exceeding the model token limit.
Every serialized input is limited by its bundle: 1536 tokens for the current
`broad-step400` release; inspect `bundle.json` for future versions. Inputs are rejected rather than silently truncated;
reduce a large state deliberately for this experimental integration.

This is wiring for experimentation. The head has not been trained or validated to
produce real market outcome probabilities. ANLI adaptation is entailment training;
do not treat an ANLI preview as an economic forecasting model. Activating this
bridge is explicit; it does not change the simulator's default scorer or rulebook.

### Second job: rating move difficulty

Since 2026-11-29 the bridge also has `rate_moves(request)`, which the DM uses as its DC rater when `dm.rater_source` is `"decision_model"` (set in `configs/dm_dynamics.json`, so the dashboard uses it). It sends one `/predict` call per month with two questions per roll move, "How hard is this move?" over the five DC levels and "How does its real cost compare with a typical project?" over the seven price multipliers. The context is a short fixed description of the game, and each question holds the blind move paraphrase, its aim and how many rivals chase the same goal, so the input stays far below the 1536-token limit. The level is the one nearest the expected DC and the multiplier the one nearest the probability-weighted geometric mean. On any failure the LLM rater rates that month. The head was not trained on difficulty, so these are plausibility judgements, not calibrated odds.

Check it against the running service:

```bash
cd sim-backend
python tools/try_dc_rater.py --url http://127.0.0.1:8765/predict
```

It rates 10 sample moves (from a sales push to a plant on Mars), then runs one mock-LLM round with the real service for the rating and the scenario pick, and prints PASS only if both used CALM. On a MacBook Air the first run took 109 s for the 10 moves with a cold cache.

## Check that CALM is really used

The simulator never stops when the decision model fails. It uses the fallback
(uniform, or code priors with the DM on) and logs a warning, so a run that
finishes does not prove CALM was used. Check it from `sim-backend/`:

```bash
python tools/verify_calm.py --mock                                # no Mac: fake /predict server
python tools/verify_calm.py --url http://127.0.0.1:8765/predict   # real service, 3 mock-LLM rounds
python tools/verify_calm.py --run runs/<run_id>                    # a run you already made
```

It prints one line per round, `CALM` or `FALLBACK` with the warning, and exits 0
only if every round was decided by CALM. By hand: in `runs/<id>/export/rounds.json`
each round needs `decision_model_id` starting with `project-calm:`,
`decision_model_fallback_used: false` and `probability_warning: null`.

Common causes of a silent fallback:
- service not running, or on another port (`PROJECT_CALM_URL`); the controls
  `serve.py` also defaults to 8765, so run one of them on another port;
- the context is over the bundle limit (1536 tokens for broad-step400); the state is
  about 1,000 tokens at the start with 3 firms, and the tool prints the estimate per round;
- the `--decision python:examples.decision_model.project_calm:ProjectCALM` flag was left out.

## Context caching: what is actually reused

There are two levels:

- **Embedding and projected-vector LRU caches:** exact unchanged serialized inputs
  skip the encoder (including prefill), then skip the head's input projection.
  Unique uncached projections are now batched in chunks of at most 256 rows per
  role, rather than synchronizing once per candidate. Projection hit/miss counters
  count unique `(role, text)` pairs, not repeated references inside one request.
- **KV prefix caches:** `CQ|A` now shares context prefill across its combined
  context+question inputs, including changed questions in subsequent requests.
  `C|QA` shares the question prefix across answers. `C|CQA` shares context across
  context+question+answer branches. Input serialization and candidate sets stay
  exactly as specified by the bundle; no retraining or layout change is involved.
  Exact token matching handles BPE boundary changes. Unchanged prefixes can survive
  between requests, with a 256 MiB KV cache cap. Larger prefixes can be reused
  within one request but are not retained across requests.

Suffix branches are sorted by length and can be encoded in batches with
independent cache rows using `--suffix-batch-size 2`, `4` or `8`. The default
stays **1**: the available CPU test did not show a batching speedup. Measure the
values on the target Mac before enabling one for the demo. Retained prefix arrays are shared through views instead of deep-copied
for each branch, and each batch owns the arrays it updates. The token budget
counts replicated prefix tokens as well as padded suffixes to bound transient KV
storage. Very long prefixes can consequently reduce the effective suffix batch size to one.

`--prefix-mode on` forces eligible prefix reuse and allows the first single
context/question request to prepare a prefix for later changed questions. `auto`
(the default) uses it for at least 256 shared tokens and three uncached branches,
or an existing cached prefix. For `CQ|A`, these branches are questions; for the
other layouts they are candidate answers. `off` disables KV reuse but keeps
embedding caching. Neither cache is persisted
to disk. Changes to context tokens, eviction, process restart, or switching a
model can require prefill again. Every successful LoRA/head switch clears caches
because old states are incompatible. The base encoder remains loaded.

Check response `cache.prefill_tokens`, `prefix_hits`, `prefix_branches`,
`embedding_hits` and `embedding_misses`. Identical fully cached requests show
zero prefill tokens. Prefix mode can be slower for short sequences; compare modes
on the actual Mac workload.

## Swap in a new LoRA AND its matching head

The encoder LoRA and head train together. Never combine a new adapter with an old
head. The historical ANLI preview can be fetched at the pinned initial release
revision and activated explicitly. It is not the current public default:

```bash
python -m mac_inference fetch-public \
  --model anli-step2600-preview --revision 14b8ee9ca2bbcf3d6cf30176ca6e6dd0aef962cf \
  --output bundles/anli-step2600-preview
curl http://127.0.0.1:8765/switch \
  -H 'Content-Type: application/json' -d '{"model":"anli-step2600-preview"}'
```

Use the exact training question for entailment (the definitions matter):

```python
from mac_inference import load_engine
from mac_inference.templates import relationship_question, CHOICES
engine = load_engine('models/qwen3-8b-int4', 'bundles/anli-step2600-preview')
result = engine.predict('A person is walking.', [{
    'question': relationship_question('Someone is moving.'),
    'choices': list(CHOICES),
}])
```

For the finished checkpoint, the model owner imports a sealed RUN directory
containing `latest.json`, metadata, `valuehead.safetensors` and the two PEFT adapter
files (no optimizer is needed):

```bash
python -m mac_inference import-checkpoint /path/to/restored/RUN \
  --output bundles/anli-final-v1
```

Publish that immutable folder under `bundles/anli-final-v1/` on the same HF repo,
including **bundle.json + head.safetensors + adapter.safetensors** in one commit.
Consumers then run `fetch-public --model anli-final-v1 --output bundles/anli-final-v1`
and POST `{"model":"anli-final-v1"}` to `/switch`. No source edit or base download
is needed. New directories are discovered automatically by `/models`.

The switch validates all files/tensors before modifying the live model, runs
under the prediction lock, restores old-only LoRA targets, and clears caches. A
validation failure leaves the current model active. There is no LoRA merge or
re-quantization. Switch back with `{"model":"calm"}` when the current default was imported to `bundles/calm`.
The repo also includes native PyTorch head weights and standard PEFT adapters
for non-MLX consumers. Those need the matching head implementation and exact
pooling/serialization; a PEFT adapter alone is not the entire CALM scorer.

## Measure and validate

```bash
python -m mac_inference benchmark \
  --encoder models/qwen3-8b-int4 --bundle bundles/calm \
  --request mac_inference/examples/knowledge.json \
  --repeats 7 --output m4-benchmark.json
```

It separates load time, cold encoding, context-embedding cache, KV-prefix-only
cache, and fully cached head work. Each phase records counters for every repeat.
`prefix_only_cached` deliberately drops embeddings/projections; `prefix_reused`
is true only if every timed repeat actually hit the prefix cache. Use a nonempty
context and `--prefix-mode on` to exercise this on the current model:

```bash
python -m mac_inference benchmark \
  --encoder models/qwen3-8b-int4 --bundle bundles/calm \
  --request mac_inference/examples/context_reuse.json --prefix-mode on \
  --repeats 7 --output m4-prefix-benchmark.json
```

Runtime 0.2.0 also combines head-output validation and softmax evaluation into
one device synchronization. Before/after CPU measurements and their limitations
are recorded in [the optimization report](project-calm-optimization.json).
These measurements do not establish an M4 or full Qwen3-8B speedup. The optional
batched-suffix experiment was slightly slower on this CPU, and the real head's
CPU timings were broadly unchanged. Context-prefix work reduction is measured
separately. Once the default Mac benchmark is saved, repeat it with
`--suffix-batch-size 2`, `4` and `8`; select the fastest setting for the actual
workload. Updating the Python runtime requires restarting the service once;
future paired weight switches still work without an encoder reload.
Inspect the `fully_cached` flag and cache misses before calling a warm timing
fully cached. Quantized encoder accuracy, sustained fanless M4 speed and Metal
memory have not been measured here. Linux MLX CPU tests cover head parity,
encoder pooling, padding, isolated prefix branches, LoRA conversion and switching.

Runtime has no PyTorch dependency. Optional arithmetic/reference tests additionally
need `torch`, `numpy` and `pytest`; install them in a separate validation environment
and run `python -m pytest mac_inference/tests`. The bridge tests run with the normal
backend test suite without MLX or model weights.
