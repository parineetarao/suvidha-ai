# Task 4: understanding queries in ten languages, with or without the LLM

Measured 2026-12-08 with `gemini-3.5-flash-lite`, the only provider with a key in this setup.

## Accuracy: rules only vs LLM

A query counts as right only if every stated fact is found and nothing is invented.

| 60 blind queries | Completely right | Stated facts found (of 151) | False facts |
|---|---|---|---|
| **Rules only, first run** | **14** | **93** | **8** |
| Rules only, now | 42 | 133 | 4 |
| **LLM only** | **42** | **144** | **14** |
| LLM corrected by rules (used by search) | 49 | 147 | 11 |

The blind queries (`tests/profile_cases_blind.py`) were written by a separate AI agent that had not seen the rules; no native
speaker has checked them. **The rows in bold are the fair ones.** The rules and the correction step were improved after seeing
the mistakes, so the other two rows are optimistic. On new queries, rules alone will land between 14 and 42: a safety net, not
a replacement for the LLM. With the untuned rules, the correction step left the LLM at 42.

| Other measurements | Rules only | LLM only | LLM corrected by rules |
|---|---|---|---|
| The 60 test queries (`CASES`) | 60 | 53 | 57 |
| 30 more queries by the same author (`HELD_OUT`) | 30 | 28 | 28 |
| Search eval, 100 cases | 100 | not run | 100 |

The first two rows favour the rules, because one author wrote both the queries and the word lists. Eight of the 60 are also
examples in the prompt. The first search eval runs gave 98 for both columns; the four failing cases were then fixed.

Blind queries completely right, by language:

| | en | hi | mr | ta | te | kn | ml | bn | gu | pa | Hindi, Latin letters | Marathi, Latin letters |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Queries | 5 | 5 | 5 | 5 | 5 | 5 | 5 | 5 | 5 | 5 | 7 | 3 |
| Rules only, first run | 1 | 0 | 0 | 1 | 1 | 2 | 2 | 0 | 1 | 2 | 3 | 1 |
| Rules only, now | 4 | 3 | 4 | 5 | 3 | 3 | 3 | 3 | 3 | 3 | 6 | 2 |
| LLM only | 4 | 3 | 3 | 3 | 3 | 4 | 4 | 3 | 3 | 3 | 6 | 3 |
| LLM corrected by rules | 4 | 3 | 5 | 5 | 4 | 3 | 4 | 5 | 3 | 3 | 7 | 3 |

## How it works

1. **LLM** (`query_understanding.py`): the prompt has 12 examples in English, Hindi, Marathi, Tamil, Bengali and Latin-letter
   Hindi. Greetings, names and bare numbers are not sent.
2. **Correction** (`rule_profile.merge`): clear words win over the LLM, such as widow, BPL, disability, SC/ST/OBC, religion and
   the state. It runs on every read, so better rules also help queries that are already cached.
3. **Fallback** (`rule_profile.extract`): reads the whole profile from word lists (`rule_words.py`) when the LLM is off or fails.

**Whose profile:** the person who needs the scheme. "My father is old and needs a pension" describes the father. "My father is a
farmer and I need a scholarship" describes the speaker. State, income, BPL, caste and religion hold for the whole family.

**Gender:** never taken from a name. If the query introduces a name, gender, religion and caste need a word that supports them.
The LLM also took drivers, builders and farmers for men, so a "male" without any supporting word is dropped: a wrong "male"
hides every scheme for women. Some men are therefore treated as gender unknown.

**needs_details:** greetings, "my name is ...", gibberish and bare numbers ask for details. One noun is enough to search:
"pension", "ghar", "business".

## When the LLM fails

- Temporary errors (429, 5xx, timeouts) are retried with pauses that double, respecting `Retry-After`. A bad key is not retried.
- A user waits at most about 20 s for the profile. After a complete failure, the LLM is left alone for 30 s.
- Failed calls are never stored, and results built on a fallback are not kept in Redis.
- `LLM_DISABLED=1` never calls the LLM and ignores its cached profiles. Searches over HTTP took about 0.3 s. Scheme names and
  texts that are not translated yet stay in English.
- `/understand` now returns `profile.source`: `llm` or `rules`.

**This matters in practice.** While collecting the last 164 answers, 48 of 212 requests failed: 42 had no answer within 15 s and
6 returned 503. Successful ones took 1.7 s (median), and one in ten over 8 s. `LLM_PROVIDERS` lists `groq`, but without a key
there is no second LLM to try.

## Limits

- The rules know words, not meaning. They miss unusual wording, spelling mistakes ("husbend") and most verb endings that show
  gender in the southern languages. They do not know cities, so "Pune" gives no state.
- The LLM still invents some facts, mostly topics and special groups.
- `PROFILE_VERSION` is now 3, so every query is sent to the LLM once more. `profile_cache.json` is not in git, and in Docker it is
  lost when the container is recreated.

## Reproduce

```
python -m pytest                                   # offline
RUN_LLM_TESTS=1 python -m pytest -m llm            # optional, slow: the 60 queries with the LLM
python -m scripts.eval_profiles --rules-only -v    # leave out --rules-only to include the LLM
python -m scripts.eval_search                      # LLM_DISABLED=1 measures rule-only search
```

In PowerShell, set variables first: `$env:LLM_DISABLED = "1"`.
