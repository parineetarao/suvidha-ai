"""
Prepares the translations of the application-preparation texts, so the pages do not wait for the LLM.

    python -m scripts.translate_ui_strings              every language, only texts that are new or changed
    python -m scripts.translate_ui_strings hi mr gu     these languages only
    python -m scripts.translate_ui_strings --check      print what is missing and change nothing

Writes app/services/apply_ui_strings.<lang>.json: {key: {"source": hash of the English text, "text": translation}}.
Only the app's own fixed texts are sent to the LLM. A translation that lost a {placeholder}, came back
unchanged or is in another script is not kept; run the script again later for those. Native speakers should review the result.
"""
import json
import re
import sys
import time

from app.services import apply_ui_strings as ui
from app.services.lazy_translate import LANG_NAMES, translate_texts

BATCH = 30
PAUSE_SECONDS = 4


# First code point of each language's 128-character Unicode block
BLOCKS = {"hi": 0x0900, "mr": 0x0900, "bn": 0x0980, "pa": 0x0A00, "gu": 0x0A80, "ta": 0x0B80, "te": 0x0C00,
          "kn": 0x0C80, "ml": 0x0D00}


def in_own_script(text, lang):
    """False for Punjabi that came back in the Urdu script, or a text left in English."""
    letters = [c for c in text if c.isalpha() and not c.isascii()]
    return bool(letters) and all(BLOCKS[lang] <= ord(c) < BLOCKS[lang] + 128 or c in "।॥‌‍" for c in letters)


def placeholders(text):
    return sorted(re.findall(r"\{[a-z_]+\}", text))


def missing_for(lang, registry):
    path = ui._DIR / f"apply_ui_strings.{lang}.json"
    try:
        done = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        done = {}
    done = {k: v for k, v in done.items() if k in registry and v.get("source") == ui.text_hash(registry[k])}
    return path, done, [k for k in registry if k not in done]


def main(argv):
    check = "--check" in argv
    langs = [a for a in argv if a in LANG_NAMES] or list(LANG_NAMES)
    registry = ui.registry()
    for lang in langs:
        path, done, todo = missing_for(lang, registry)
        print(f"{lang}: {len(done)} ready, {len(todo)} to translate")
        if check or not todo:
            continue
        for i in range(0, len(todo), BATCH):
            batch = todo[i:i + BATCH]
            english = [registry[k] for k in batch]
            for key, source, text in zip(batch, english, translate_texts(english, lang)):
                if text != source and placeholders(text) == placeholders(source) and in_own_script(text, lang):
                    done[key] = {"source": ui.text_hash(source), "text": text}
            path.write_text(json.dumps(dict(sorted(done.items())), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            time.sleep(PAUSE_SECONDS)
        left = [k for k in registry if k not in done]
        print(f"{lang}: {len(done)} of {len(registry)} ready" + (f"; still missing: {left[:8]}" if left else ""))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
