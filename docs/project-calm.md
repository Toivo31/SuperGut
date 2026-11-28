# Project CALM: inference and weight handoff

Project CALM is the public name for our experimental 30M candidate-scoring head
with a Qwen3-8B encoder. Model repository: **[Toivo31/Project-CALM](https://huggingface.co/Toivo31/Project-CALM)**.
The initial release contains the pretrained head plus a separately named,
intermediate ANLI LoRA/head pair. The preview is step 2600 of 5090, not the finished
training run. No final ANLI test score or calibrated market forecasting claim is
attached to it. The default remains the pretrained `base-30m` head.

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
python -m mac_inference fetch-public --model base-30m --output bundles/base-30m
python -m mac_inference prepare-encoder --output models/qwen3-8b-int4
python -m mac_inference serve \
  --encoder models/qwen3-8b-int4 --bundle bundles/base-30m \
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
Every serialized input is limited by its bundle: 2048 tokens for the pretrained
head, 8192 for the ANLI preview. Inputs are rejected rather than silently truncated;
reduce a large state deliberately for this experimental integration.

This is wiring for experimentation. The head has not been trained or validated to
produce real market outcome probabilities. ANLI adaptation is entailment training;
do not treat an ANLI preview as an economic forecasting model. Activating this
bridge is explicit; it does not change the simulator's default scorer or rulebook.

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
- the context is over the bundle limit (2048 tokens for base-30m); the state is
  about 1,000 tokens at the start with 3 firms, and the tool prints the estimate per round;
- the `--decision python:examples.decision_model.project_calm:ProjectCALM` flag was left out.

## Context caching: what is actually reused

There are two levels:

- **Embedding and projected-vector LRU caches:** exact unchanged serialized inputs
  skip the encoder (including prefill), then skip the head's input projection.
  The initial `CQ|A` bundle combines context and question on one side, with raw
  answer embeddings on the other. Reusing the same context AND question hits that
  cache. A changed question requires a new context/question encoding.
- **KV prefix cache for `C|CQA`:** the ANLI pair encodes context separately and
  context+question+answer for each candidate. The engine prefills the common token
  prefix once, forks its cache per candidate, and processes only each suffix.
  Exact token matching handles BPE boundary changes. Unchanged prefixes can
  survive between requests, with a 256 MiB KV cache cap. Larger prefixes can be
  reused within one request but are not retained across requests.

`--prefix-mode on` forces eligible prefix reuse. `auto` (the default) uses it for
at least 256 shared tokens and three uncached candidates, or an existing cached
prefix. `off` disables KV reuse but keeps embedding caching. Prefix sharing is
only wired for contextual `C|CQA` bundles; changing the pretrained layout to get
caching would change model behavior and is not done. Neither cache is persisted
to disk. Changes to context tokens, eviction, process restart, or switching a
model can require prefill again. Every successful LoRA/head switch clears caches
because old states are incompatible. The base encoder remains loaded.

Check response `cache.prefill_tokens`, `prefix_hits`, `prefix_branches`,
`embedding_hits` and `embedding_misses`. Identical fully cached requests show
zero prefill tokens. Prefix mode can be slower for short sequences; compare modes
on the actual Mac workload.

## Swap in a new LoRA AND its matching head

The encoder LoRA and head train together. Never combine a new adapter with an old
head. The initial preview can be fetched and activated explicitly:

```bash
python -m mac_inference fetch-public \
  --model anli-step2600-preview --output bundles/anli-step2600-preview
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
re-quantization. Switch back with `{"model":"base-30m"}`.
The repo also includes native PyTorch head weights and standard PEFT adapters
for non-MLX consumers. Those need the matching head implementation and exact
pooling/serialization; a PEFT adapter alone is not the entire CALM scorer.

## Measure and validate

```bash
python -m mac_inference benchmark \
  --encoder models/qwen3-8b-int4 --bundle bundles/base-30m \
  --request mac_inference/examples/knowledge.json \
  --repeats 7 --output m4-benchmark.json
```

It separates load time, cold encoding, context cache and fully cached head work.
Inspect the `fully_cached` flag and cache misses before calling a warm timing
fully cached. Quantized encoder accuracy, sustained fanless M4 speed and Metal
memory have not been measured here. Linux MLX CPU tests cover head parity,
encoder pooling, padding, isolated prefix branches, LoRA conversion and switching.

Runtime has no PyTorch dependency. Optional arithmetic/reference tests additionally
need `torch`, `numpy` and `pytest`; install them in a separate validation environment
and run `python -m pytest mac_inference/tests`. The bridge tests run with the normal
backend test suite without MLX or model weights.
