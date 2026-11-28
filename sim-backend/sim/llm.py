"""Minimal OpenRouter client with JSON parsing, one retry, cost tracking and a mock mode."""
import json
import re
import time

import requests


class BudgetExceeded(RuntimeError):
    pass


class LLMClient:
    def __init__(self, cfg, mock_fn=None):
        self.cfg = cfg
        self.mock = cfg.get("mock", False)
        self.mock_fn = mock_fn
        self.cost_usd = 0.0
        self.calls = []          # log of every call: role, tokens, cost, ok, fallback

    def model_for(self, role):
        """llm.role_models maps a role prefix (e.g. "dm_narrator", "dm_", "firm:") to a model; longest prefix wins."""
        rm = self.cfg.get("role_models") or {}
        hits = [k for k in rm if role.startswith(k)]
        return rm[max(hits, key=len)] if hits else self.cfg["model"]

    def _post(self, messages, model=None):
        c = self.cfg
        r = requests.post(
            c["base_url"],
            headers={"Authorization": f"Bearer {c['api_key']}", "Content-Type": "application/json"},
            json={"model": model or c["model"], "messages": messages, "temperature": c["temperature"],
                  "max_tokens": c["max_tokens"], "response_format": {"type": "json_object"},
                  "usage": {"include": True}},
            timeout=c["timeout_s"],
        )
        r.raise_for_status()
        return r.json()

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
                "system": system, "user": user}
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
        for attempt in range(self.cfg["retries"] + 1):
            meta["attempts"] = attempt + 1
            t0 = time.time()
            try:
                resp = self._post(messages, meta["model"])
                u = resp.get("usage", {}) or {}
                cost = float(u.get("cost") or 0.0)
                self.cost_usd += cost
                meta["cost_usd"] += cost
                meta["prompt_tokens"] += u.get("prompt_tokens", 0)
                meta["completion_tokens"] += u.get("completion_tokens", 0)
                meta["latency_s"] = round(time.time() - t0, 2)
                text = resp["choices"][0]["message"]["content"]
                meta["raw"] = text[:4000]
                out = validate(self.parse_json(text))
                meta["ok"] = True
                meta["parsed"] = out
                self.calls.append(meta)
                return out, meta
            except Exception as e:  # noqa: BLE001 - any failure -> retry, then fallback
                err = f"{type(e).__name__}: {e}"
                if attempt < self.cfg["retries"]:
                    time.sleep(min(2 ** attempt, 8))   # back off before retrying (rate limits, transient errors)
                messages = messages[:2] + [{"role": "user", "content":
                    user + f"\n\nYour previous answer was invalid ({err[:200]}). Reply with valid JSON only, in the exact schema."}]
        meta["fallback"] = True
        meta["error"] = err
        out = validate(fallback)
        meta["parsed"] = out
        self.calls.append(meta)
        return out, meta
