"""
The fixed texts of the application-preparation pages, and their translations.

Only texts listed in apply_ui_strings.json can be translated here, so the endpoint cannot be used to translate
(and so leak to the LLM) anything a user typed. frontend/lib/apply/ui-strings.en.json is the same file;
tests/test_apply_ui_strings.py fails if the two differ.

Translations prepared ahead with scripts/translate_ui_strings.py live in apply_ui_strings.<lang>.json and are
used first. A text without a prepared translation goes through lazy_translate (cached), and stays English if
that fails.
"""
import hashlib
import json
from functools import lru_cache
from pathlib import Path

from app.services.lazy_translate import LANG_NAMES, translate_texts

_DIR = Path(__file__).parent
MAX_KEYS = 400
MAX_KEY_LENGTH = 64
MAX_TEXT_LENGTH = 400
_BATCH = 40


@lru_cache(maxsize=1)
def registry():
    """{key: English text}."""
    data = json.loads((_DIR / "apply_ui_strings.json").read_text(encoding="utf-8"))
    assert all(isinstance(v, str) and 0 < len(v) <= MAX_TEXT_LENGTH for v in data.values())
    return data


def text_hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


@lru_cache(maxsize=1)
def hash_allowlist():
    """{hash of the English text: key}: a page may ask by hash instead of by key."""
    return {text_hash(v): k for k, v in registry().items()}


@lru_cache(maxsize=16)
def _prepared(lang):
    try:
        data = json.loads((_DIR / f"apply_ui_strings.{lang}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    en = registry()
    # a prepared translation is tied to the English text it was made from
    return {k: v["text"] for k, v in data.items()
            if isinstance(v, dict) and k in en and v.get("source") == text_hash(en[k]) and v.get("text")}


def resolve(keys):
    """Registry keys for the requested keys or hashes; None if any of them is not ours."""
    reg, hashes = registry(), hash_allowlist()
    out = []
    for k in keys:
        if not isinstance(k, str) or len(k) > MAX_KEY_LENGTH:
            return None
        key = k if k in reg else hashes.get(k)
        if key is None:
            return None
        out.append(key)
    return out


def strings_for(lang, keys=None, use_llm=True):
    """{key: text in lang} for the given registry keys (all when None). English where no translation exists."""
    reg = registry()
    keys = list(reg) if keys is None else keys
    if lang == "en" or lang not in LANG_NAMES:
        return {k: reg[k] for k in keys}
    ready = _prepared(lang)
    out = {k: ready[k] for k in keys if k in ready}
    todo = [k for k in keys if k not in out]
    if use_llm:
        for i in range(0, len(todo), _BATCH):
            batch = todo[i:i + _BATCH]
            out.update(zip(batch, translate_texts([reg[k] for k in batch], lang)))
    return {k: out.get(k, reg[k]) for k in keys}
