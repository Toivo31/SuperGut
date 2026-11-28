"""Decision model interface (owned by the friend's trained model).

Contract: evaluate(request: dict) -> response: dict
  request  follows schemas/decision_request.schema.json
  response follows schemas/decision_response.schema.json:
     {"schema_version": "0.1", "round": t, "model_id": str,
      "probabilities": {scenario_id: p, ...},     # required, p >= 0, sums to 1
      "x_override": {firm_id: {market_id: {x_name: value}}}   # optional, applied after the scenario
     }
Stubs below stand in until the real model exists.
"""
import math

import numpy as np
import requests

X_OVERRIDE_INPUTS = ("marginal_cost", "appeal", "capacity", "market_access", "fixed_cost")


class DecisionModel:
    model_id = "base"

    def evaluate(self, request):
        raise NotImplementedError


class UniformStub(DecisionModel):
    model_id = "uniform-stub"

    def evaluate(self, request):
        ids = [s["scenario_id"] for s in request["scenarios"]]
        return {"schema_version": request["schema_version"], "round": request["round"],
                "model_id": self.model_id, "probabilities": {i: 1.0 / len(ids) for i in ids}}


class RandomStub(DecisionModel):
    model_id = "random-dirichlet-stub"

    def __init__(self, seed=0):
        self.rng = np.random.default_rng(seed)

    def evaluate(self, request):
        ids = [s["scenario_id"] for s in request["scenarios"]]
        p = self.rng.dirichlet(np.ones(len(ids)))
        return {"schema_version": request["schema_version"], "round": request["round"],
                "model_id": self.model_id, "probabilities": dict(zip(ids, map(float, p)))}


class HTTPDecisionModel(DecisionModel):
    """POSTs the request JSON to the friend's service and returns its JSON reply."""
    model_id = "http"

    def __init__(self, url, timeout=60):
        self.url, self.timeout = url, timeout

    def evaluate(self, request):
        r = requests.post(self.url, json=request, timeout=self.timeout)
        r.raise_for_status()
        return r.json()


class PythonDecisionModel(DecisionModel):
    """Loads the friend's class from "python:package.module:ClassName" and calls its evaluate(request)."""

    def __init__(self, spec, seed=0):
        import importlib
        mod, cls = spec.split(":", 2)[1:]
        obj = getattr(importlib.import_module(mod), cls)
        try:
            self.inner = obj(seed=seed)
        except TypeError:
            self.inner = obj()
        self.model_id = getattr(self.inner, "model_id", cls)

    def evaluate(self, request):
        return self.inner.evaluate(request)


class PriorStub(DecisionModel):
    """Uses the DM's code priors (request.scenarios[].code_prior, schema 0.2); uniform when they are absent."""
    model_id = "code-prior"

    def evaluate(self, request):
        sc = request["scenarios"]
        if all("code_prior" in s for s in sc):
            p = {s["scenario_id"]: float(s["code_prior"]) for s in sc}
        else:
            p = {s["scenario_id"]: 1.0 / len(sc) for s in sc}
        return {"schema_version": request["schema_version"], "round": request["round"], "model_id": self.model_id,
                "probabilities": p}


def _build(kind, strategy_cfg, seed):
    if kind == "prior":
        return PriorStub()
    if kind == "uniform":
        return UniformStub()
    if kind == "random":
        return RandomStub(seed)
    if kind == "http":
        return HTTPDecisionModel(strategy_cfg["decision_model_url"], strategy_cfg.get("decision_model_timeout_s", 60))
    if kind.startswith("python:"):
        return PythonDecisionModel(kind, seed)
    raise ValueError(f"unknown decision_model {kind!r}")


def make_decision_model(strategy_cfg, seed):
    """Returns (model, fallback). With decision_model_enabled False the fallback is used every round.
    The fallback also answers any round where the real model raises, times out or returns an invalid reply."""
    fallback = _build(strategy_cfg.get("decision_model_fallback", "uniform"), strategy_cfg, seed)
    if not strategy_cfg.get("decision_model_enabled", True):
        return fallback, fallback
    return _build(strategy_cfg["decision_model"], strategy_cfg, seed), fallback


def validate_response(resp, request):
    """Check and normalise probabilities. Raises ValueError on a broken response."""
    if not isinstance(resp, dict):
        raise ValueError("response must be a JSON object")
    if "round" in resp and resp["round"] != request["round"]:
        raise ValueError(f"response is for round {resp['round']!r}, request was round {request['round']}")
    ids = [s["scenario_id"] for s in request["scenarios"]]
    probs = resp.get("probabilities")
    if not isinstance(probs, dict):
        raise ValueError("response.probabilities must be an object")
    missing = [i for i in ids if i not in probs]
    extra = [k for k in probs if k not in ids]
    if missing or extra:
        raise ValueError(f"scenario ids mismatch: missing {missing}, extra {extra}")
    if any(isinstance(probs[i], bool) or not isinstance(probs[i], (int, float)) for i in ids):
        raise ValueError("probabilities must be numbers")
    p = {i: float(probs[i]) for i in ids}
    if any(not math.isfinite(v) for v in p.values()):
        raise ValueError("probabilities must be finite")
    if any(v < 0 for v in p.values()):
        raise ValueError("negative probability")
    tot = sum(p.values())
    if tot <= 0:
        raise ValueError("probabilities sum to 0")
    _check_x_override(resp.get("x_override"))
    warn = None if abs(tot - 1) < 1e-6 else f"probabilities summed to {tot:.6f}; renormalised"
    return {i: v / tot for i, v in p.items()}, warn


def _check_x_override(xo):
    """Optional x_override: {firm_id: {market_id: {input: value}}}, inputs x1-x5, finite values >= 0.
    A broken one makes the whole reply invalid, so the round uses the fallback (and no override)."""
    if xo is None:
        return
    if not isinstance(xo, dict) or not all(isinstance(v, dict) for v in xo.values()):
        raise ValueError("x_override must be {firm_id: {market_id: {input: value}}}")
    for per_m in xo.values():
        for vals in per_m.values():
            if not isinstance(vals, dict):
                raise ValueError("x_override must be {firm_id: {market_id: {input: value}}}")
            for k, v in vals.items():
                if k not in X_OVERRIDE_INPUTS:
                    raise ValueError(f"x_override input {k!r} is not one of {X_OVERRIDE_INPUTS}")
                if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0:
                    raise ValueError(f"x_override value for {k} must be a finite number >= 0")
