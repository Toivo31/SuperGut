# How-to: calibrate the price layer and attach a decision model

Two step-by-step recipes. Run every command from `sim-backend/` after `pip install -r requirements.txt`. For the background, see [calibration.md](calibration.md) and [decision-model-handoff.md](decision-model-handoff.md).

## 1. Run calibration mode

Calibration fits the price layer (no LLMs, no DM) to the Vireon case data. It is optional. A normal `run.py` never uses its results unless you pass them in yourself.

**Step 1: get the data.** The Vireon CSVs are not in the repo. Point to them in one of three ways, in this order of precedence: `--data-dir /path`, the `VIREON_DATA_DIR` environment variable, or the default folder `/mnt/project-files/vireon-data`.

**Step 2: run it.**

```bash
python calibrate.py --data-dir /path/to/vireon-data     # about 1.5 min
```

Useful options:

| Option | What it does |
| --- | --- |
| `--bootstrap 30` | Adds 90% uncertainty bands from 30 refits (about 5 min) |
| `--fit-rho` | Also fits how steeply cost rises near capacity |
| `--fx-exposure 0.3` | Sets the rivals' EUR cost sensitivity to USD/EUR (default 0, because the data has no FX signal) |
| `--price-lag 1` | Months between a duty change and Vireon's price response (default 1) |
| `--no-sensitivity` | Skips the sensitivity refits, which makes it faster |
| `--out DIR` | Output folder (default `runs/calibration/<timestamp>/`) |

**Step 3: read the outputs** in `runs/calibration/<timestamp>/`:

| File | What it tells you |
| --- | --- |
| `calibration_summary.md` | Start here. The fitted parameters with standard errors, fit and test error for each moment, the sensitivity refits and the separator-duty counterfactual |
| `calibration_report.json` | The same plus the monthly model and data series, the correlation matrix and the bootstrap bands, for plots |
| `calibrated_overlay.json` | The fitted sigma and utilisation as a `run.py --config` overlay |

How to read them:
- **Fitted values.** Expect sigma (CES elasticity) about 3.71 and utilisation about 78%. These are well identified. Churn is weakly identified, and the churn price slope is not identified at all.
- **Test RMSE versus naive.** The fit uses Dec 2024 to Nov 2025 and is tested on Dec 2025 to Nov 2026 with no refit. A test RMSE below the naive one means the model beats "carry the last 3 months forward".
- **"Noise units".** The test error divided by the data's noise. Around 1 to 2 is good, and above 3 is a real miss.
- **Bootstrap bands** (with `--bootstrap`) measure data noise only. The realised test error is 2 to 3 times wider. That gap is model error, and it is the number to quote.

**Step 4 (optional): use the fit in a run.**

```bash
python run.py --mock --rounds 3 --config runs/calibration/<timestamp>/calibrated_overlay.json
```

This is never done automatically. The main sim models a tariff as a cost add-on, while the calibration models duty on list value with a commission wedge. With the overlay, a 10% cost shock passes through about 0.4 instead of about 0.9. See [calibration.md, "Relation to the main simulation"](calibration.md#relation-to-the-main-simulation).

**Check the code without data:** `python -m pytest tests/test_calibration.py`.

## 2. Attach a decision model

Each round the sim sends the decision model a JSON request with the state and the scenarios (4 in the live setup). The model returns one probability per scenario, and the sim draws the outcome from those probabilities. The model is called once per round. If it fails, the round uses a fallback and the run goes on (see "Check it worked" below). The fields are in [decision-model-handoff.md](decision-model-handoff.md), the schemas in `sim-backend/schemas/`, and examples in `sim-backend/examples/decision_request_example.json` and `decision_response_example.json`.

### Option A: a Python class

1. Copy the template `examples/decision_model/my_model.py`. It needs a `model_id`, an `__init__(self, seed=0)` (load weights here) and `evaluate(self, request)`. `evaluate` returns:
   ```json
   {"schema_version": "<from request>", "round": 3, "model_id": "my-model-v0",
    "probabilities": {"S1": 0.5, "S2": 0.3, "S3": 0.2}}
   ```
   There must be one key for every `scenario_id` in the request. The values must not be negative and should sum to 1. Any other sum is renormalised with a warning.
2. Run it:
   ```bash
   python run.py --mock --rounds 3 --decision python:examples.decision_model.my_model:MyDecisionModel
   ```
   Or put it in a config: `{"strategy": {"decision_model": "python:your_module:YourClass"}}`. From Python, use `Simulation(cfg, decision_model=YourClass())`.

### Option B: an HTTP service

1. Serve an endpoint that takes the request as a `POST` JSON body and replies `200` with the response JSON (same shape as above).
2. Put this in a config file:
   ```json
   {"strategy": {"decision_model": "http",
                 "decision_model_url": "http://localhost:8000/decide",
                 "decision_model_timeout_s": 60}}
   ```
3. `python run.py --mock --rounds 3 --config my_config.json`.

### Option C: Project CALM (the friend's model)

CALM runs as an HTTP service on an Apple Silicon Mac. A bridge class turns the sim request into CALM's format.

1. On the Mac, set it up once and start the service. The full commands are in [project-calm.md](project-calm.md). In short: `python -m mac_inference fetch-public ...`, `prepare-encoder ...`, then `serve ...`. The first download is about 16 GB. The service listens on `http://127.0.0.1:8765/predict`.
2. Port clash: `serve.py` (the UI's control API) also defaults to 8765. If you run both, start one on another port, for example `python serve.py --port 8770`. If CALM is elsewhere, set `PROJECT_CALM_URL=http://host:port/predict`.
3. Run the sim with the bridge:
   ```bash
   python run.py --mock --rounds 3 --decision python:examples.decision_model.project_calm:ProjectCALM
   ```
4. Check it (next section). The current CALM release (`broad-step400`) takes at most 1,536 tokens, and the bridge trims the state to fit: it rounds numbers, drops the per-firm profit breakdown, and if the input is still too long it retries with leaner versions of the state before falling back to equal odds. CALM is not trained on market outcomes, so treat its odds as experimental.

### Option D: off

`--no-decision-model`, or `{"strategy": {"decision_model_enabled": false}}`. Every round then uses the fallback. With the live DM config that means equal odds over the 4 scenarios. Each move's own outcome is still decided by the d20 roll, so only the follow-on consequences are picked at random.

### Check it worked

The sim never stops on a decision-model error, so check that it really ran.

- **CALM:** `python tools/verify_calm.py` does it for you. It exits 0 only if every round was decided by CALM.
  ```bash
  python tools/verify_calm.py --mock                                # fake CALM server, no Mac needed
  python tools/verify_calm.py --url http://127.0.0.1:8765/predict   # the real service, 3 mock-LLM rounds
  python tools/verify_calm.py --run runs/<run_id>                   # check a run you already made
  ```
  Extra options: `--rounds N`, `--dm` (switch the DM on as well), `--token-limit N` (default 1536, the current release's limit).
- **Any model:** open `runs/<run_id>/export/rounds.json` (made by the run, or by `python tools/export_run.py runs/<run_id>`) and look at each round. Check that `decision_model_id` is yours (for CALM it starts with `project-calm:`), `decision_model_fallback_used` is `false` and `probability_warning` is `null`. If the fallback was used, `probability_warning` says why: an exception, a timeout, a missing or unknown scenario id, a negative value or an all-zero reply.
