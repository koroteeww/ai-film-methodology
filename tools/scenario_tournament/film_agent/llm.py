"""OpenRouter client (stdlib only). Claude models do the thinking; OpenRouter's web
plugin does online research. Every call is cached in SQLite and its cost logged."""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.request

from . import db

API = "https://openrouter.ai/api/v1"


def load_env():
    env_path = db.ROOT / ".env"
    if env_path.exists():
        for ln in env_path.read_text(encoding="utf8").splitlines():
            ln = ln.strip()
            if ln and not ln.startswith("#") and "=" in ln:
                k, v = ln.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


load_env()


def cfg(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


class BudgetExceeded(RuntimeError):
    pass


class LLMError(RuntimeError):
    """The API failed after retries. Callers that keep state (the tournament) catch this and stop cleanly."""


class Session:
    """Tracks spend for one command so a run can't silently burn money.

    `nonce` is part of the cache key, so a deliberate retry gets a fresh answer instead of the cached one.
    `tag` is not part of the key; it only labels the call in the spend log (per phase)."""

    def __init__(self, max_usd: float | None = None, dry_run=False):
        self.spent = 0.0
        self.max_usd = max_usd if max_usd is not None else float(cfg("MAX_USD_PER_RUN", "3"))
        self.dry_run = dry_run
        self.calls = 0          # paid (non-cached) calls made
        self.cache_hits = 0
        self.by_tag: dict[str, dict] = {}
        self.reasoning_off: set[str] = set()   # models called with reasoning disabled (short JSON answers)

    def _log(self, tag, cost, cached, tin=0, tout=0):
        t = self.by_tag.setdefault(tag, {"calls": 0, "cached": 0, "usd": 0.0, "tokens_in": 0, "tokens_out": 0})
        t["cached" if cached else "calls"] += 1
        t["usd"] += cost
        t["tokens_in"] += tin
        t["tokens_out"] += tout

    def chat(self, con, model: str, messages: list[dict], *, web=False, json_mode=False,
             temperature=0.7, max_tokens=6000, use_cache=True, nonce=None, tag="other", accept=None) -> dict:
        """accept(text) -> bool: an answer it rejects is returned but not cached, so a resume asks again."""
        body = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "usage": {"include": True},
        }
        if web:
            body["plugins"] = [{"id": "web", "max_results": int(cfg("WEB_MAX_RESULTS", "5"))}]
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        if model in self.reasoning_off:
            # reasoning models can spend the whole output budget thinking and return no answer
            body["reasoning"] = {"enabled": False}
        keyed = dict(body, _nonce=nonce) if nonce is not None else body
        key = hashlib.sha256(json.dumps(keyed, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

        if use_cache:
            row = con.execute("SELECT response FROM llm_cache WHERE key=?", (key,)).fetchone()
            if row:
                self.cache_hits += 1
                self._log(tag, 0.0, True)
                return json.loads(row["response"])

        if self.dry_run:
            print(f"\n--- DRY RUN: would call {model} (web={web}) ---")
            print(messages[-1]["content"][:1500])
            return {"text": "{}" if json_mode else "(dry run)", "citations": [], "cost": 0.0}

        if self.spent >= self.max_usd:
            raise BudgetExceeded(f"Budget {self.max_usd} USD reached (spent {self.spent:.3f}).")
        out = self._call(body, tag)
        self.calls += 1
        self.spent += out["cost"]
        self._log(tag, out["cost"], False, out.get("tokens_in", 0), out.get("tokens_out", 0))
        # never cache an empty or unparseable answer: a resume must be able to retry it
        good = bool(out["text"].strip()) and (not json_mode or parse_json(out["text"])) and (accept is None or accept(out["text"]))
        if good:
            con.execute(
                "INSERT OR REPLACE INTO llm_cache(key, model, response, cost_usd, created_at) VALUES (?,?,?,?,?)",
                (key, model, json.dumps(out, ensure_ascii=False), out["cost"], db.now()),
            )
            con.commit()
        return out

    def _call(self, body: dict, tag: str) -> dict:
        api_key = cfg("OPENROUTER_API_KEY")
        if not api_key or api_key.startswith("sk-or-PASTE"):
            raise SystemExit("OPENROUTER_API_KEY is not set. Put it in .env in the project folder.")
        req = urllib.request.Request(
            f"{API}/chat/completions",
            data=json.dumps(body).encode(),
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "X-Title": "film-brain-agent",
            },
        )
        last = None
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=300) as r:
                    data = json.loads(r.read())
                break
            except urllib.error.HTTPError as e:
                last = f"OpenRouter error {e.code}: {e.read().decode(errors='replace')[:800]}"
                if e.code not in (408, 429, 500, 502, 503, 504):
                    raise LLMError(last)
            except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as e:
                last = f"network error: {e}"
            time.sleep(5 * (attempt + 1) ** 2)
        else:
            raise LLMError(last or "unknown error")
        if "choices" not in data:
            raise LLMError(f"OpenRouter returned no choices: {str(data)[:500]}")
        msg = data["choices"][0]["message"]
        citations = [
            {"url": a["url_citation"]["url"], "title": a["url_citation"].get("title", ""),
             "content": a["url_citation"].get("content", "")[:500]}
            for a in msg.get("annotations", []) or [] if a.get("type") == "url_citation"
        ]
        usage = data.get("usage") or {}
        return {"text": msg.get("content") or "", "citations": citations, "cost": float(usage.get("cost") or 0),
                "tokens_in": int(usage.get("prompt_tokens") or 0), "tokens_out": int(usage.get("completion_tokens") or 0)}


def parse_json(text: str) -> dict:
    """Tolerant JSON extraction (models sometimes wrap JSON in fences)."""
    text = text.strip()
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return {}
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return {}


def list_models(filter_text="anthropic") -> list[str]:
    with urllib.request.urlopen(f"{API}/models", timeout=60) as r:
        data = json.loads(r.read())
    return sorted(m["id"] for m in data["data"] if filter_text in m["id"])


# Fallback prices (USD per token) seen on OpenRouter on 27 Nov 2026, used when the price list can't be fetched.
FALLBACK_PRICES = {
    "deepseek/deepseek-v4-pro": (0.000000888188, 0.0000015082),
    "deepseek/deepseek-v4.1-flash-1017": (0.00000015, 0.0000006),
    "deepseek/deepseek-v4.1-flash": (0.00000014, 0.00000042),
    "deepseek/deepseek-v4-flash": (0.00000009, 0.00000018),
}


def model_prices(ids: list[str]) -> dict[str, tuple[float, float]]:
    """(prompt, completion) USD per token for each model id. The price list is public and free to read."""
    out = {}
    try:
        with urllib.request.urlopen(f"{API}/models", timeout=30) as r:
            data = json.loads(r.read())
        table = {m["id"]: m.get("pricing") or {} for m in data["data"]}
        for i in ids:
            if i in table:
                out[i] = (float(table[i].get("prompt") or 0), float(table[i].get("completion") or 0))
    except Exception:
        pass
    for i in ids:
        out.setdefault(i, FALLBACK_PRICES.get(i, (0.000003, 0.000015)))
    return out


def count_tokens(text: str) -> int:
    """Rough token count. CJK text (the craft skills) is about one token per character."""
    cjk = sum(1 for ch in text if "　" <= ch <= "鿿" or "＀" <= ch <= "￯")
    return cjk + (len(text) - cjk) // 4 + 1
