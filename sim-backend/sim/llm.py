"""Minimal OpenRouter client with JSON parsing, one retry, cost tracking and a mock mode."""
import hashlib
import json
import re
import time
from queue import Empty, Full, LifoQueue

import requests


class SystemPrompt(str):
    """String-compatible prompt with a reusable prefix and uncached live details."""
    def __new__(cls, prefix, suffix=""):
        value = super().__new__(cls, prefix + suffix)
        value.cache_prefix_length = len(prefix)
        return value


class BudgetExceeded(RuntimeError):
    pass


class LLMClient:
    def __init__(self, cfg, mock_fn=None):
        self.cfg = cfg
        self.mock = cfg.get("mock", False)
        self.mock_fn = mock_fn
        self.cost_usd = 0.0
        self.calls = []          # log of every call: role, tokens, cost, ok, fallback
        self._http_pool = LifoQueue(maxsize=8)

    def __getstate__(self):
        # Connections and queue locks must never enter simulation checkpoints.
        return {key: value for key, value in self.__dict__.items() if key != "_http_pool"}

    def __setstate__(self, state):
        self.__dict__.update(state)
        self._http_pool = LifoQueue(maxsize=8)

    def model_for(self, role):
        """llm.role_models maps a role prefix (e.g. "dm_narrator", "dm_", "firm:") to a model; longest prefix wins."""
        rm = self.cfg.get("role_models") or {}
        hits = [k for k in rm if role.startswith(k)]
        return rm[max(hits, key=len)] if hits else self.cfg["model"]

    def _post(self, messages, model=None):
        c = self.cfg
        model = model or c["model"]
        # A breakpoint only on the reusable system prefix avoids writing a new
        # paid cache entry for every changing monthly state. Other providers
        # retain their own implicit caching behavior.
        messages = [dict(message) for message in messages]
        caching = c.get("prompt_cache", True) and model.startswith("anthropic/")
        system = messages[0]["content"]
        prefix_length = getattr(system, "cache_prefix_length", len(system))
        prefix, suffix = system[:prefix_length], system[prefix_length:]
        if caching:
            messages[0]["content"] = [{"type": "text", "text": prefix,
                                        "cache_control": {"type": "ephemeral"}}]
            if suffix:
                messages[0]["content"].append({"type": "text", "text": suffix})
        payload = {"model": model, "messages": messages, "temperature": c["temperature"],
                   "max_tokens": c["max_tokens"], "response_format": {"type": "json_object"},
                   "usage": {"include": True}}
        if c.get("prompt_cache", True) and c.get("provider", "openrouter") == "openrouter":
            # Keep provider routing stable even when the monthly user message
            # changes. Only a hash of the system instructions is sent as the ID.
            payload["session_id"] = "supergut-" + hashlib.sha256(prefix.encode()).hexdigest()[:32]
        try:
            session = self._http_pool.get_nowait()
        except Empty:
            session = requests.Session()
        try:
            with session.post(
                c["base_url"],
                headers={"Authorization": f"Bearer {c['api_key']}", "Content-Type": "application/json"},
                json=payload, timeout=c["timeout_s"],
            ) as response:
                response.raise_for_status()
                return response.json()
        finally:
            # Each in-flight call leases its own session: firm calls are parallel.
            # Pool ownership survives the short-lived per-round thread executor.
            session.cookies.clear()
            try:
                self._http_pool.put_nowait(session)
            except Full:
                session.close()

    @staticmethod
    def parse_json(text):
        text = (text or "").strip()
        text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.M).strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            m = re.search(r"\{.*\}", text, flags=re.S)
            if m:
                return json.loads(m.group(0))
            raise

    def call_json(self, role, system, user, validate, fallback):
        """Return (parsed_dict, meta). `validate(d)` returns a cleaned dict or raises.
        On repeated failure returns `fallback` with meta['fallback']=True."""
        meta = {"role": role, "model": self.model_for(role), "ok": False, "fallback": False,
                "attempts": 0, "cost_usd": 0.0, "prompt_tokens": 0, "completion_tokens": 0,
                "system": system, "user": user, "cached_tokens": 0, "cache_write_tokens": 0}
        if self.mock:
            meta.update(ok=True, model="mock")
            out = validate(self.mock_fn(role, user))
            meta["parsed"] = out
            self.calls.append(meta)
            return out, meta
        if not self.cfg.get("api_key"):
            raise RuntimeError("No OpenRouter key: set OPENROUTER_API_KEY or create .openrouter_key (or run with --mock)")
        if self.cost_usd >= self.cfg["budget_usd_per_run"]:
            raise BudgetExceeded(f"LLM budget {self.cfg['budget_usd_per_run']} USD reached")
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        err = None
        started = time.monotonic()
        for attempt in range(self.cfg["retries"] + 1):
            meta["attempts"] = attempt + 1
            t0 = time.time()
            try:
                resp = self._post(messages, meta["model"])
                u = resp.get("usage", {}) or {}
                cost = float(u.get("cost") or 0.0)
                self.cost_usd += cost
                details = u.get("prompt_tokens_details") or {}
                meta["cached_tokens"] += details.get("cached_tokens") or 0
                meta["cache_write_tokens"] += details.get("cache_write_tokens") or 0
                meta["cost_usd"] += cost
                meta["prompt_tokens"] += u.get("prompt_tokens", 0)
                meta["completion_tokens"] += u.get("completion_tokens", 0)
                meta["latency_s"] = round(time.time() - t0, 2)
                text = resp["choices"][0]["message"]["content"]
                meta["raw"] = text[:4000]
                out = validate(self.parse_json(text))
                meta["elapsed_s"] = round(time.monotonic() - started, 3)
                meta["ok"] = True
                meta["parsed"] = out
                self.calls.append(meta)
                return out, meta
            except Exception as e:  # noqa: BLE001 - any failure -> retry, then fallback
                err = f"{type(e).__name__}: {e}"
                if attempt < self.cfg["retries"]:
                    time.sleep(min(2 ** attempt, 8))   # back off before retrying (rate limits, transient errors)
                messages = messages[:2] + [{"role": "user", "content":
                    f"Your previous answer was invalid ({err[:200]}). Reply with valid JSON only, in the exact schema."}]
        meta["elapsed_s"] = round(time.monotonic() - started, 3)
        meta["fallback"] = True
        meta["error"] = err
        out = validate(fallback)
        meta["parsed"] = out
        self.calls.append(meta)
        return out, meta
