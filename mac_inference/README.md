# 30M decision head on a MacBook Air M4

This engine serves the existing **Qwen3-8B encoder at 4-bit**, followed by the
30,290,577-parameter interaction head. It uses MLX on Apple Silicon, pools the last
real decoder token after final RMSNorm, and never computes vocabulary logits or
generates text. Python 3.11+ and an Apple Silicon Mac are the serving target.
The defaults target a **24 GB M4 Air**.

The public release pointer selects `broad-step1293`, the completed run’s best
development LoRA/head bundle using `C|CQA` with a 1536-token limit.
Exact parameters, revision and checksums are recorded in
[the release record](../docs/project-calm-release.json). The original portable package also
contains the pretrained `base-30m` head, from the verified
`midtrain-1m-hardneg/step-1000000/width-688.safetensors` checkpoint.
Runtime serving needs no private HF token once a bundle is local. `fetch-public`
without `--model` follows the pinned public `release.json` default; it does not
activate or download later releases automatically.
The 4B-parameter Qwen encoder is incompatible with this head's 4096-D embedding
space; this implementation keeps the original 8B architecture.

## Start on the Mac

From the extracted package, or this repository:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r mac_inference/requirements-mac.txt

python -m mac_inference fetch-public --output bundles/calm

# One-time public download and local conversion of the EXACT training base revision.
# Output is MLX affine 4-bit, group size 64; no models are uploaded.
python -m mac_inference prepare-encoder --output models/qwen3-8b-int4

python -m mac_inference serve \
  --encoder models/qwen3-8b-int4 \
  --bundle bundles/calm \
  --bundles-dir bundles
```

The original public download is around 16 GB before quantization; allow disk space
for both that HF cache and the converted model. Conversion is lazy, but its peak
memory has not been measured on this M4 Air. Runtime quantized weights are roughly
4–5 GB, plus approximately 121 MB for the FP32 head, adapter weights, activations,
and bounded caches. The 87.3M-parameter incoming rank-32 LoRA is roughly 349 MB in
FP32. Total process memory depends on input lengths and batches; the benchmark
reports memory counters on the actual machine.

The current public paired head/adapter can be downloaded without a token:

```bash
python -m mac_inference fetch-public --output bundles/calm
```

This resolves the HF revision once and downloads the manifest and all paired
artifacts at that exact commit. Hashes and bundle identity must verify before the
folder becomes available. Use `--revision COMMIT_SHA` to reproduce a release.
Private bucket fetching remains available for owner-only training checkpoints.
See [Project CALM handoff](../docs/project-calm.md) for the public release,
SuperGut integration, and versioned LoRA/head updates.

## Predict

```bash
curl http://127.0.0.1:8765/predict \
  -H 'Content-Type: application/json' \
  -d '{"context":"Ocean tides are affected by gravitational forces.","questions":[{"question":"What causes tides on Earth?","choices":["The Moon’s gravity.","Photosynthesis.","Sound waves."]}]}'
```

The response contains ordered `probabilities`, `logits`, selected choice indices,
active `bundle_id`, timing, and cache counters. Softmax probabilities are relative
to each candidate set and are not calibrated confidence. Every question needs at
least two choices; separate questions never attend to one another. Candidate sets
are kept whole, including 77- and 151-option intent questions; head batching only
groups independent questions.

Direct Python:

```python
from mac_inference import load_engine

engine = load_engine("models/qwen3-8b-int4", "bundles/calm")
result = engine.rank(
    "Ocean tides are affected by gravitational forces.",
    ["The Moon's gravity.", "Photosynthesis.", "Sound waves."],
    question="What causes tides on Earth?",
)
```

For many questions against a passage, use `engine.predict(context, questions)`.
The bundle controls serialization. The historical pretrained head uses `CQ|A`:
context plus question is encoded separately from raw answers. Incoming paired
ANLI snapshots supply their actual `C|CQA`, `C|QA`, or `CQ|A` layout automatically.
No chat template, hidden reasoning text, truncation, or extra labels are inserted.

## Switch incoming LoRA/head weights

The encoder remains resident. Import a **sealed paired checkpoint**, including its
matching head, before switching. The current training pipeline changes both LoRA
and head weights, so an adapter alone does not establish a valid trained pair.

```bash
# RUN contains latest.json and its referenced checkpoint directory.
# Only metadata.json, valuehead.safetensors, and the two PEFT adapter files
# are required. training.pt is never downloaded or loaded.
python -m mac_inference import-checkpoint /path/to/restored/RUN \
  --output bundles/anli-v1

curl http://127.0.0.1:8765/switch \
  -H 'Content-Type: application/json' \
  -d '{"model":"anli-v1"}'
```

Or fetch the inference artifacts directly from the private bucket. `--prefix`
must identify the HF directory containing `latest.json`:

```bash
python -m mac_inference fetch-checkpoint \
  --token-file /path/to/owner-only-bucket-token \
  --prefix EXACT_EXPERIMENT_PREFIX/RUN_DIRECTORY \
  --output bundles/anli-v2

curl http://127.0.0.1:8765/switch \
  -H 'Content-Type: application/json' -d '{"model":"anli-v2"}'
```

New bundle folders are discovered without restarting the server. `GET /models`
lists them; `GET /health` shows the active bundle and cache usage. Switching back
to `base-30m` removes every active LoRA projection and restores the pretrained
head. In Python use `engine.switch("bundles/anli-v2")`.

Imports verify the source checkpoint identity and inference-file hashes, split
PyTorch's packed attention QKV weights, transpose PEFT A/B matrices into MLX
orientation, and preserve `alpha/r` scaling (or rsLoRA's `alpha/sqrt(r)`). All tensor
shapes and finiteness checks complete before live encoder changes. A failed switch
leaves the previous model active. Requests and switches share a lock; in-flight
predictions complete before a switch. Embedding, projection, tokenizer, and prefix
caches clear after each successful model change. Import into a new immutable
folder each time; do not overwrite active bundle files in place.

Supported adapters are standard linear PEFT LoRA, including partial layer sets.
DoRA, trainable base biases/modules, fan-in/fan-out transposed layers, and per-layer
rank/alpha overrides are rejected explicitly. No merge or re-quantization occurs
on the serving path.

For the incoming ANLI `defined_relationships_v1` question, use the exact training
wording, including the relationship definitions:

```python
from mac_inference.templates import relationship_question, CHOICES

engine.switch("bundles/anli-v1")
result = engine.predict("A person is walking.", [{
    "question": relationship_question("Someone is moving."),
    "choices": list(CHOICES),
}])
```

## Performance controls and measurement

The encoder deduplicates texts, sorts uncached inputs by length, and batches up to
8 sequences within a 2048 padded-token budget. Each real sequence starts at RoPE
position zero; right padding cannot affect earlier real tokens in the causal
decoder. Pooling gathers the last real token and FP32-normalizes it.

The LRU stores up to 2048 embeddings and 2048 projected vectors. The token cache
has a total-token bound. Prefix caching uses exact common **token**
prefixes, including BPE boundary handling, with an isolated cache fork per branch.
Persistent KV storage is capped at 256 MiB; larger prefixes may still be reused
within one request. Runtime 0.2.0 also shares context prefixes across `CQ|A`
questions and question prefixes across `C|QA` answers, without changing layouts.
Suffix batching is opt-in with `--suffix-batch-size 2`, `4` or `8`; default 1
preserves sequential suffix execution because the CPU comparison did not show
a batching speedup. Length sorting and the token budget include replicated prefix
tokens when batching. Each batch owns its updated KV arrays; retained prefixes are
shared through array views instead of being deep-copied per candidate.
`--prefix-mode auto` uses an unbenchmarked heuristic: at least 256 common tokens
and three uncached branches, or an existing reusable prefix. In `CQ|A`, the
branches are questions. Use `on` to cache a first single-question context for
later changed questions. Compare `on` and `off` on the target workload; prefix
reuse is not always faster.

Head input projections are batched in chunks of up to 256 unique rows per role.
Projection counters count unique role/text pairs. Cached projections are still
reused, and output validation/softmax share one synchronization.

The head keeps its FP32 weights and exact GELU. Its unusual per-head dimension of
86 is zero-padded to 96 for Metal-friendly attention, while retaining the original
`1/sqrt(86)` scale and slicing outputs back. This does not change the intended
attention calculation or require retraining.

Measure the actual Mac rather than treating CPU validation as an M4 speed result:

```bash
python -m mac_inference benchmark \
  --encoder models/qwen3-8b-int4 --bundle bundles/calm \
  --request mac_inference/examples/knowledge.json \
  --repeats 7 --output m4-benchmark.json
```

The report separates model loading, uncached embeddings, context-embedding cache,
KV-prefix-only reuse, and fully cached embeddings/projections. The prefix-only
phase clears embeddings and projections while keeping KV/token caches;
`prefix_reused` is true only when every timed repeat reports a prefix hit.
`cache_runs` records every repeat's counters. For a meaningful prefix measurement,
use `mac_inference/examples/context_reuse.json` and `--prefix-mode on`.
Timed requests include head work and
Python API overhead; loading and kernel warmup are excluded from inference
latency. Check the `fully_cached` flag: workloads larger than the configured
cache may still have misses in the warm phase. It also reports MLX allocated memory and peak process RSS. Seven repeats
are descriptive, not a robust tail-latency estimate. Use representative contexts
and candidate counts, and repeat sustained workloads on the fanless Air.

MLX affine 4-bit is a different quantizer from the CUDA NF4 evaluation pipeline.
M4 Metal latency, peak memory, and quantized-encoder accuracy have **not** been
measured here. Validate quality before replacing a production CUDA service.
The mathematical head port and adapter conversion were checked on MLX's Linux
CPU backend; no Apple hardware was available in this workspace.

## Validation

The checked test suite covers PyTorch head parity, full tiny Qwen3 encoder pooling,
causal right-padding equivalence, prefix branch isolation, 4-bit base projections,
PEFT scaling/transposition, rollback to base, cache invalidation, HTTP switching,
new bundle discovery, sealed checkpoint import without optimizer pickle, and the
exact ANLI template. A real 30M checkpoint and a real 252-projection/36-block
rank-32 adapter were imported. `validation.json` in the portable package records
actual numerical errors. Runtime serving has no PyTorch dependency.

References: [MLX LM](https://github.com/ml-explore/mlx-lm),
[MLX installation](https://ml-explore.github.io/mlx/build/html/install.html), and
[MLX attention API](https://ml-explore.github.io/mlx/build/html/python/_autosummary/mlx.core.fast.scaled_dot_product_attention.html).
