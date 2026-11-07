"""Minimal Anthropic Messages API client (standard library only).

Set ANTHROPIC_API_KEY to go live. Without a key the app runs in DEMO mode (see demo.py).
MAINS_MODEL picks the model; the default is claude-sonnet-5-5. After the golden-set harness
shows which cheaper model labels as accurately as a human, change it here — nothing else moves.

NOTE: written against the public Messages API shape and exercised only against mocked
responses in tests. Your first live call is the real integration test.
"""
from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request

API_URL = os.environ.get("ANTHROPIC_API_URL", "https://api.anthropic.com/v1/messages")
DEFAULT_MODEL = "claude-sonnet-5-5"
API_VERSION = "2023-06-01"


class LLMError(RuntimeError):
    pass


def is_live() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def model_name() -> str:
    return os.environ.get("MAINS_MODEL", DEFAULT_MODEL)


def extract_json(text: str):
    """Pull the JSON object out of a model reply, tolerating code fences and stray prose."""
    s = text.strip()
    s = re.sub(r"^```(?:json)?\s*|\s*```$", "", s, flags=re.I)
    start, end = s.find("{"), s.rfind("}")
    if start == -1 or end == -1 or end < start:
        raise ValueError("no JSON object found in model reply")
    return json.loads(s[start : end + 1])


def call(system: str, blocks: list[dict], *, max_tokens: int = 2500, temperature: float | None = 0.0) -> dict:
    """One Messages API call. Returns {text, tokens_in, tokens_out, tokens_cached, latency_ms, model}."""
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise LLMError("ANTHROPIC_API_KEY is not set")
    body = {
        "model": model_name(),
        "max_tokens": max_tokens,
        "system": system,
        "messages": [{"role": "user", "content": blocks}],
    }
    use_temp = temperature is not None
    last_err = "unknown error"
    for attempt in range(3):
        payload = dict(body)
        if use_temp:
            payload["temperature"] = temperature
        req = urllib.request.Request(
            API_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={"x-api-key": key, "anthropic-version": API_VERSION, "content-type": "application/json"},
            method="POST",
        )
        t0 = time.time()
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                data = json.loads(r.read())
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")
            last_err = f"API error {e.code}: {detail[:300]}"
            if e.code == 400 and use_temp and "temperature" in detail.lower():
                use_temp = False  # some models reject the parameter; retry without it
                continue
            if e.code in (429, 500, 502, 503, 529) and attempt < 2:
                time.sleep(2 * (attempt + 1))
                continue
            raise LLMError(last_err)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last_err = f"network error: {e}"
            if attempt < 2:
                time.sleep(2 * (attempt + 1))
                continue
            raise LLMError(last_err)
        text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
        u = data.get("usage", {}) or {}
        return {
            "text": text,
            "tokens_in": int(u.get("input_tokens", 0)) + int(u.get("cache_creation_input_tokens", 0) or 0),
            "tokens_cached": int(u.get("cache_read_input_tokens", 0) or 0),
            "tokens_out": int(u.get("output_tokens", 0)),
            "latency_ms": int((time.time() - t0) * 1000),
            "model": data.get("model", model_name()),
        }
    raise LLMError(last_err)
