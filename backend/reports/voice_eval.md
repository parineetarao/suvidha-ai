# Voice input: what was measured (8 Dec 2026)

Scope: English, Hindi, Marathi, Gujarati. Audio: 6 sentences per language, spoken by gTTS (clean synthetic speech;
real voices on phone microphones will do worse). Machine: 16-core laptop CPU, no GPU, faster-whisper 1.1.0, int8.

## Character error rate and time per sentence

| Model | English | Hindi | Marathi | Gujarati | Time per sentence |
|---|---|---|---|---|---|
| tiny (old default) | 0% | wrong, Latin letters | wrong | wrong, Latin letters | about 1 s |
| small | 0% | 15% | 31% | 90% (written in Devanagari) | 3-6 s |
| small + script hint | 0% | 16% | 25% | 89% (loops) | 3-6 s, up to 48 s |
| large-v3-turbo + script hint | 0% | 7% | 16% | 20% | 8-13 s with 8 threads |

tiny was tested on one sentence per language only. The "script hint" is `SCRIPT_HINTS` in `voice_service.py`.
Threads for large-v3-turbo: 4 threads 14 s, 8 threads 9-10 s, 16 threads 8-9 s. Beam size 1 instead of 5 saves 0-3 s.

## From speech to profile

The transcript is read by word rules (`voice_profile_service.parse_profile`). A transcript can be readable and still
miss a rule because of spelling ("महराष्ट्रा", "लाक", "ખેડુત"). With large-v3-turbo, the profile read from the
transcript was the same as the profile read from the original sentence in 6/6 English, 4/6 Hindi, 2/6 Marathi and
3/6 Gujarati sentences.

## Second measurement: 10 sentences per language, spelling repair, speed (8 Dec 2026)

Measured with `python -m scripts.eval_voice` on the 40 sentences of `scripts/voice_sentences.py` (age, state,
occupation, income, category, widow, student, disability, housing), again spoken by gTTS. Real voices have not been
measured yet: recordings go in `voice_recordings/<lang>/<NN>_<speaker>.<ext>` (not in git) and the same command
scores them.

`voice_profile_service.respell` now puts right the speech model's spellings of words the rules look for before the
profile is read: sound-alike spellings ("लाक", "चात्र", "ખેડુત"), one small slip in a longer word ("महराष्ट्रा",
"करनाटक"), words split in two ("तमिल नाडु") and numbers written as words before years or money ("बावन साल" -> 52).
Same transcripts before and after (large-v3-turbo, beam 5, 8 threads):

| Language | Character error rate | Seconds per clip | Same profile as the sentence | Widow, student, housing the same | Every stated fact found |
|---|---|---|---|---|---|
| English | 3.7% | 6.5 | 8/10 -> 10/10 | 10/10 -> 10/10 | 9/10 -> 10/10 |
| Hindi | 6.9% | 8.3 | 3/10 -> 8/10 | 9/10 -> 10/10 | 3/10 -> 8/10 |
| Marathi | 16.7% | 8.2 | 1/10 -> 7/10 | 9/10 -> 10/10 | 2/10 -> 7/10 |
| Gujarati | 20.7% | 12.2 | 1/10 -> 5/10 | 8/10 -> 10/10 | 1/10 -> 5/10 |
| All | 12.0% | 8.8 | 13/40 -> 30/40 | 36/40 -> 40/40 | 15/40 -> 30/40 |

"Same profile" compares the eight fields of `parse_profile`; widow, student and housing are read with
`rule_profile.extract`. What still fails is mostly a wrong transcript ("55-60" for 45, "15,000" for 50 thousand,
Gujarati sentences cut off at the end). "साथ साल" for 60 is left unread because it could as well be सात. A few repairs
are a list of misspellings seen in these 40 clips (`_HEARD_AS`), so real voices will score lower than this table.
Run over the 6,096 Hindi, Marathi and Gujarati words of the scheme texts, the repair changed 16, each to another
spelling of the same word. Tailoring in Marathi ("शिवणकाम") and Gujarati
("સિલાઈ") was in no word list at first and has been added: all 40 written sentences are now fully read, and the
Marathi transcript "शिवन काम" is read too (the counts above include it). The Gujarati transcript "સીલાયનો" is not.

Speed, all 40 clips per setting, with the repair:

| Beam | Threads | Mean seconds per clip | Character error rate en / hi / mr / gu | Same profile |
|---|---|---|---|---|
| 5 | 8 | 8.8 and 9.2 (two runs) | 3.7 / 6.9 / 16.7 / 20.7% | 30/40 |
| 2 | 8 | 7.2 | 3.7 / 7.5 / 16.7 / 22.0% | 31/40 |
| 1 | 8 | 7.1 | 3.7 / 7.7 / 18.7 / 24.2% | 29/40 |
| 5 | 16 | 8.3 | 3.7 / 6.9 / 16.7 / 20.7% | 30/40 |
| 1 | 16 | 8.1 | 3.7 / 7.7 / 18.7 / 24.2% | 29/40 |

Other work was running on the machine, so differences under a second are noise.

## Decisions

- Beam size stays 5 and threads stay 8 (`BEAM_SIZE`, `CPU_THREADS` in `voice_service.py`). Beam 1 saves about 2 s
  and beam 2 about 1.5 s per sentence, but both raise the error rate in Hindi and Gujarati (beam 1 in Marathi too).
  16 threads give the same transcripts for half a second at most and leave no core for the rest of the API.

- `VOICE_MODEL_SIZE` defaults to `large-v3-turbo`: it is the smallest model that writes all four languages in their
  own script. It needs about 2 GB of RAM and a 1.6 GB download on first start.
- About 10 seconds per sentence is too slow to be the main way in, so in browsers that have speech recognition
  (Chrome, Edge, Safari) the pages use it first (`frontend/lib/speech-input.ts`) and the server model is the fallback.
  `NEXT_PUBLIC_VOICE_INPUT=server` turns the browser path off. The browser path has not been measured here.
- Silence: a clip whose loudest half second is below RMS 0.004 is not sent to the model, and segments with
  `no_speech_prob` of 0.6 or more are dropped. Whisper returned "You" for 4 s of silence (no_speech_prob 0.84);
  real speech scored 0.05 or less.
- The 0.35 confidence floor in the frontend is kept: large-v3-turbo scored 0.72-0.96 on the test sentences.
