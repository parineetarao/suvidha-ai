"""
One place that talks to LLM providers. Groq, Gemini and Cerebras all expose an
OpenAI-compatible /chat/completions endpoint, so plain httpx is enough.
Providers are tried in the order given by LLM_PROVIDERS (e.g. "gemini,groq");
one is used only if its key (and model) are set.

Temporary failures (429, 5xx, timeouts) are retried with exponentially growing pauses. LLM_DISABLED=1 makes every
call fail at once, so the app runs on rules and stored translations only.
"""
import json
import logging
import os
import random
import time

import httpx
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

PROVIDERS = {
    "groq": {"url": "https://api.groq.com/openai/v1/chat/completions",
             "key": "GROQ_API_KEY", "model": "GROQ_MODEL", "default_model": "openai/gpt-oss-120b"},
    "gemini": {"url": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
               "key": "GEMINI_API_KEY", "model": "GEMINI_MODEL", "default_model": ""},
    "cerebras": {"url": "https://api.cerebras.ai/v1/chat/completions",
                 "key": "CEREBRAS_API_KEY", "model": "CEREBRAS_MODEL", "default_model": "gpt-oss-120b"},
}


class LLMError(Exception):
    def __init__(self, message, statuses=None):
        super().__init__(message)
        self.statuses = statuses or []


def _chain():
    chain = []
    for name in [n.strip().lower() for n in os.environ.get("LLM_PROVIDERS", "groq").split(",") if n.strip()]:
        cfg = PROVIDERS.get(name)
        if not cfg:
            logger.warning("Unknown LLM provider '%s' in LLM_PROVIDERS", name)
            continue
        key = os.environ.get(cfg["key"])
        model = os.environ.get(cfg["model"]) or cfg["default_model"]
        if key and model:
            chain.append((name, cfg["url"], key, model))
    return chain


COOLDOWN = 30.0          # seconds
_down_until = 0.0


def disabled():
    return os.environ.get("LLM_DISABLED", "").strip().lower() in ("1", "true", "yes", "on")


def cooling_down():
    """True shortly after every provider failed for a user request."""
    return time.monotonic() < _down_until


def _temporary(status):
    return status in (0, -1, 408, 429) or status >= 500      # 0: no answer, -1: unreadable answer


def _ask(name, url, key, model, prompt, timeout):
    """(status, reply, seconds the provider asks us to wait)"""
    try:
        r = httpx.post(
            url,
            headers={"Authorization": f"Bearer {key}"},
            json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0},
            timeout=timeout,
        )
    except httpx.HTTPError as exc:
        logger.warning("%s request failed: %s", name, type(exc).__name__)
        return 0, None, 0.0
    if r.status_code != 200:
        logger.warning("%s returned %s", name, r.status_code)      # not the body: it can quote the prompt
        wait = r.headers.get("retry-after", "")
        return r.status_code, None, float(wait) if wait.replace(".", "", 1).isdigit() else 0.0
    try:
        return 200, r.json()["choices"][0]["message"]["content"] or "", 0.0
    except (KeyError, IndexError, TypeError, ValueError):
        logger.warning("%s returned an unreadable body", name)
        return -1, None, 0.0


def chat_json(prompt: str, timeout: float = 60.0, *, attempts: int = 3, pause: float = 2.0,
              deadline: float | None = None, interactive: bool = False) -> str:
    """Returns the model's raw text reply. Raises LLMError if every provider fails.

    attempts: rounds over all providers; the pause between rounds doubles each time (with some jitter).
    deadline: seconds after which no further request is started, for callers with a user waiting.
    interactive: after a complete failure, further interactive calls fail at once for COOLDOWN seconds, so one
    outage costs the user one wait and not one per call, and an exhausted quota is not hammered."""
    global _down_until
    if disabled():
        raise LLMError("LLM switched off (LLM_DISABLED)")
    if interactive and cooling_down():
        raise LLMError("All providers failed a moment ago; not asking again yet")
    chain = _chain()
    if not chain:
        raise LLMError("No LLM provider configured (check LLM_PROVIDERS and the API keys)")
    start, statuses = time.monotonic(), []
    for n in range(attempts):
        retry, wait = [], 0.0
        for provider in chain:
            left = timeout if deadline is None else min(timeout, deadline - (time.monotonic() - start))
            if left <= 0:
                break
            status, reply, asked = _ask(*provider, prompt, left)
            if status == 200:
                return reply
            statuses.append(status)
            if _temporary(status):
                retry.append(provider)
                wait = min(wait, asked) if len(retry) > 1 else asked
        chain = retry                        # a bad key or model does not get better by waiting
        wait = max(wait, pause * 2 ** n * random.uniform(0.8, 1.2))
        if not chain or n == attempts - 1 or (deadline is not None and time.monotonic() - start + wait >= deadline):
            break
        time.sleep(min(wait, 60.0))
    if interactive:
        _down_until = time.monotonic() + COOLDOWN
    raise LLMError(f"All providers failed (statuses={statuses})", statuses)


def parse_json(text: str):
    """Extracts the first JSON object from a reply, tolerating code fences or stray text."""
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("no JSON object in LLM reply")
    return json.loads(text[start:end + 1])
