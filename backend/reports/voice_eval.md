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

## Decisions

- `VOICE_MODEL_SIZE` defaults to `large-v3-turbo`: it is the smallest model that writes all four languages in their
  own script. It needs about 2 GB of RAM and a 1.6 GB download on first start.
- About 10 seconds per sentence is too slow to be the main way in, so in browsers that have speech recognition
  (Chrome, Edge, Safari) the pages use it first (`frontend/lib/speech-input.ts`) and the server model is the fallback.
  `NEXT_PUBLIC_VOICE_INPUT=server` turns the browser path off. The browser path has not been measured here.
- Silence: a clip whose loudest half second is below RMS 0.004 is not sent to the model, and segments with
  `no_speech_prob` of 0.6 or more are dropped. Whisper returned "You" for 4 s of silence (no_speech_prob 0.84);
  real speech scored 0.05 or less.
- The 0.35 confidence floor in the frontend is kept: large-v3-turbo scored 0.72-0.96 on the test sentences.
