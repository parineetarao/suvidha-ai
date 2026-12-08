"""
Measures voice input on recordings: character error rate, time per clip, and whether the profile read from the
transcript is the one read from the sentence that was spoken.

Recordings (never in git):  voice_recordings/<lang>/<NN>_<speaker>.<wav|mp3|m4a|webm|ogg|flac>
                            e.g. voice_recordings/hi/03_karina.m4a = sentence 3 of scripts/voice_sentences.py in Hindi

  python -m scripts.eval_voice                        # every recording, the server's settings
  python -m scripts.eval_voice --make-gtts            # first make the missing synthetic clips (NN_gtts.mp3)
  python -m scripts.eval_voice --speaker karina -v    # one speaker, every transcript and every difference
  python -m scripts.eval_voice --beam 1 --threads 16  # try other decoding settings
  python -m scripts.eval_voice --json out.json        # keep transcripts and times
  python -m scripts.eval_voice --reuse out.json       # no model: read the profiles again from kept transcripts

Columns: "same profile" = parse_profile(transcript) equals parse_profile(sentence), all eight fields.
"same w/s/h" = widow, student and housing need, as rule_profile.extract reads them, are equal too.
"facts found" = the transcript gives every fact in voice_sentences.EXPECTED; "(text)" is the same check on the
written sentence, the ceiling the word rules allow.
"""
import argparse
import json
import re
import sys
import time
import unicodedata
from pathlib import Path

from app.services import rule_profile
from app.services.voice_profile_service import parse_profile, respell
from scripts.voice_sentences import EXPECTED, SENTENCES

AUDIO = {".wav", ".mp3", ".m4a", ".webm", ".ogg", ".flac", ".mp4", ".aac"}
CLIP_NAME = re.compile(r"^(\d{1,2})_(.+)$")
LANGUAGE_NAMES = {"en": "English", "hi": "Hindi", "mr": "Marathi", "gu": "Gujarati"}


def letters(text):
    """Text for comparing: no punctuation, no case, one space between words."""
    text = unicodedata.normalize("NFC", text).lower()
    kept = "".join(c if unicodedata.category(c)[0] in "LMN" else " " for c in text)
    return " ".join(kept.split())


def edits(a, b):
    """Levenshtein distance."""
    row = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        previous, row[0] = row[0], i
        for j, cb in enumerate(b, 1):
            previous, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, previous + (ca != cb))
    return row[-1]


def read(text, language):
    """(the eight parse_profile fields, widow/student/housing from rule_profile)"""
    rules = rule_profile.extract(respell(text, language))        # the spelling repairs parse_profile makes for itself
    extra = {"widow": rules["is_widow"] is True, "student": rules["is_student"] is True,
             "housing": "housing" in rules["topics"] or "housing" in rules["household_needs"]}
    return parse_profile(text, language), extra


def has_facts(profile, extra, expected):
    found = {**profile, **extra}
    return all(set(v) <= set(found[k]) if isinstance(v, list) else found[k] == v for k, v in expected.items())


def find_clips(folder, languages, speaker):
    clips = []
    for language in languages:
        for path in sorted((folder / language).glob("*")):
            name = CLIP_NAME.match(path.stem)
            if path.suffix.lower() not in AUDIO or not name:
                continue
            number = int(name[1])
            if not 1 <= number <= len(SENTENCES[language]):
                print(f"skipped {path}: no sentence {number}", file=sys.stderr)
            elif speaker in (None, name[2]):
                clips.append((language, number, name[2], path))
    return clips


def make_gtts(folder, languages):
    from gtts import gTTS

    for language in languages:
        (folder / language).mkdir(parents=True, exist_ok=True)
        for number, sentence in enumerate(SENTENCES[language], 1):
            path = folder / language / f"{number:02d}_gtts.mp3"
            if not path.exists():
                gTTS(text=sentence, lang=language).save(str(path))
                print(f"made {path}", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default="voice_recordings")
    ap.add_argument("--lang", action="append", choices=SENTENCES)
    ap.add_argument("--speaker")
    ap.add_argument("--model", help="default: VOICE_MODEL_SIZE")
    ap.add_argument("--beam", type=int, help="default: voice_service.BEAM_SIZE")
    ap.add_argument("--threads", type=int, help="default: voice_service.CPU_THREADS")
    ap.add_argument("--make-gtts", action="store_true")
    ap.add_argument("--reuse", help="a file written by --json: its transcripts and times are used, the model is not run")
    ap.add_argument("--json")
    ap.add_argument("-v", action="store_true")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    folder, languages = Path(args.dir), args.lang or list(SENTENCES)
    if args.make_gtts:
        make_gtts(folder, languages)
    clips = find_clips(folder, languages, args.speaker)
    if not clips:
        sys.exit(f"No recordings in {folder.resolve()}. Expected {folder}/<lang>/<NN>_<speaker>.<ext>, see the top of this file.")

    kept, service = {}, None
    if args.reuse:
        saved = json.loads(Path(args.reuse).read_text(encoding="utf-8"))
        kept, settings = {row["clip"]: row for row in saved["clips"]}, saved["settings"]
    else:
        from app.services import voice_service as vs

        service = vs.VoiceService(args.model, args.beam, args.threads)
        service.load()
        if not service.is_ready:
            sys.exit("The speech model could not be loaded.")
        settings = {"model": service.model_size, "beam": service.beam_size, "threads": service.cpu_threads}
        service.transcribe(clips[0][3].read_bytes(), clips[0][0])      # warm-up, so the first clip is timed fairly

    rows = []
    for language, number, speaker, path in clips:
        key = path.relative_to(folder).as_posix()
        if service:
            start = time.perf_counter()
            result = service.transcribe(path.read_bytes(), language)
            seconds, transcript, duration = time.perf_counter() - start, result["text"], result["duration"]
        elif key in kept:
            seconds, transcript, duration = kept[key]["seconds"], kept[key]["transcript"], kept[key]["duration"]
        else:
            print(f"skipped {key}: not in {args.reuse}", file=sys.stderr)
            continue
        sentence = SENTENCES[language][number - 1]
        want, got = letters(sentence), letters(transcript)
        (said, said_extra), (heard, heard_extra) = read(sentence, language), read(transcript, language)
        differences = {k: (said[k], heard[k]) for k in said if said[k] != heard[k]}
        differences |= {k: (said_extra[k], heard_extra[k]) for k in said_extra if said_extra[k] != heard_extra[k]}
        rows.append({
            "clip": key, "language": language, "sentence": number, "speaker": speaker, "duration": duration,
            "seconds": round(seconds, 2), "transcript": transcript, "edits": edits(want, got), "length": len(want),
            "same_profile": said == heard, "same_extra": said_extra == heard_extra,
            "text_has_facts": has_facts(said, said_extra, EXPECTED[number - 1]),
            "transcript_has_facts": has_facts(heard, heard_extra, EXPECTED[number - 1]),
            "differences": {k: [repr(a), repr(b)] for k, (a, b) in differences.items()},
        })
        if args.v:
            row = rows[-1]
            print(f"\n{key}  CER {row['edits'] / row['length']:.0%}  {row['seconds']:.1f} s\n  said : {sentence}\n  heard: {transcript}")
            for field, (a, b) in differences.items():
                print(f"  {field}: {a!r} -> {b!r}")
            if not row["text_has_facts"]:
                print("  the written sentence itself is not fully understood")

    print(f"\nmodel {settings['model']}, beam {settings['beam']}, {settings['threads']} threads"
          + (f" (transcripts from {args.reuse})" if args.reuse else "") + "\n")
    print("| Language | Clips | Character error rate | Seconds per clip (mean / slowest) | Same profile | Same w/s/h | Facts found | Facts found (text) |")
    print("|---|---|---|---|---|---|---|---|")
    for language in [*languages, None]:
        part = [r for r in rows if language in (None, r["language"])]
        if not part or (language is None and len(languages) == 1):
            continue
        count = lambda field: f"{sum(r[field] for r in part)}/{len(part)}"
        times = [r["seconds"] for r in part]
        print(f"| {LANGUAGE_NAMES.get(language, language) if language else 'All'} | {len(part)} "
              f"| {sum(r['edits'] for r in part) / sum(r['length'] for r in part):.1%} "
              f"| {sum(times) / len(times):.1f} / {max(times):.1f} | {count('same_profile')} | {count('same_extra')} "
              f"| {count('transcript_has_facts')} | {count('text_has_facts')} |")
    if args.json:
        Path(args.json).write_text(json.dumps({"settings": settings, "clips": rows}, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
