# Task 5: auditing and repairing scheme specs and tags

Measured 2026-12-08 on the local database (515 published schemes). Re-tagging used `gemini-3.5-flash-lite`.

## Result

| | Before | After |
|---|---|---|
| Schemes flagged by the audit | 64 | 52 |
| Certain repairs open | 6 | 0 |
| Questions for a person (`spec_audit.csv`) | 63 | 55 |
| Search eval with the LLM | 100 of 100 | 100 of 100 |
| Search eval with `LLM_DISABLED=1` | 100 of 100 (task 4) | 100 of 100 |

15 schemes changed. Every change filled an empty field; no existing value was replaced. Few repairs were possible because the
obvious gaps, such as girls' schemes without a gender, had already been closed in task 2.

The eval did not improve because it was already at 100. Comparing the full result lists shows the effect: 18 of 100 changed.

- **Removed:** `agia` (a school for classes 1 to 12) from 8 lists of college students, `elgbcdc` (a loan for professional degrees)
  from 5 lists, mostly school students, and `scpsuk` (awards up to postgraduate) from 3.
- **Added:** `pdos` and `mgjsmoss` (study abroad) for "I am an SC student", and `pmbjp` (opening a Janaushadhi Kendra) for 5
  queries from people who are unemployed or want to start a business.

## What was changed

**Repairs by rule: 5 fields on 4 schemes** (log: `spec_repairs.jsonl`)

| Scheme | Filled |
|---|---|
| `ais-sc` (reviewed), `pdos`, `vphdseitftphdc` | occupation: student |
| `mgjsmoss` | occupation: student; categories: SC, ST, OBC, Minority |

A sixth, `sss`, was undone. Its minority restriction was already stored as a special group, and the duplicate made this
minority-only loan appear for everyone who asked for a loan. The rule now recognises this, and the log shows both steps.

**Re-tagging: 13 schemes** (two of them also above). All 64 flagged schemes were sent to the LLM, which proposed changes to 17.
Each was checked against the scheme's text, and 7 schemes had a wrong answer:

| Scheme | Wrong answer | Now |
|---|---|---|
| `nssfp`, `pmbjp` | limited to one field of study | no limit |
| `maddapp-i`, `mgs-tbocwwb` | women only, although fathers can apply | no limit |
| `scpsuk` | included PhD | secondary to postgraduate |
| `mgpss`, `tgspces` | yarn subsidy as agriculture, photo contest as employment | empty again, on the human list |

The first five are recorded in `tag_fixes.py`, so re-tagging cannot bring them back. `mbs-t`, which has the same wording as
`mgs-tbocwwb`, was added as well.

## How it works

- **`scripts/audit_specs.py`** compares name, description and eligibility text with the spec, in both directions: facts the spec
  lacks, and restrictions the text never mentions. It never writes to the database.
- **`scripts/repair_specs.py`** fills a field only if it is empty and the text settles it. For example, one sentence says "the
  applicant must belong to ..." and lists nothing but known categories, and no other part of the text offers an alternative.
- **`scripts/tag_schemes.py --fill`** is new. Without it, a re-tag either leaves empty topics and levels empty or, with `--redo`,
  replaces good ones.

A choice such as "SC, or disabled, or women" is not flagged: by the existing convention it is stored as no restriction.

## For a person to decide

`spec_audit.csv` has 55 rows on 52 schemes. "Suggested" is what the keyword points to, not an answer. Start with these:

| Scheme | Question |
|---|---|
| `stgca` | The name and description say ST, the eligibility text says SC. The spec says SC. |
| `pdos` | The description limits it to SC/ST, the spec does not. The minimum age of 21 looks like a misread upper limit. |
| `manf` | A fellowship for M.Phil and PhD, tagged from class 11 upwards |
| `slesvkspy` | Old-age pension without a minimum age; the text gives 55, 58 and 60 |
| `ppmbocwwb` | Pension "upon attaining 60", but the spec allows only age 60 exactly |
| `vcf-sc`, `mgs`, `amcsy` | The name or description limits them to certain castes, the spec does not |

14 rows say "no topic at all", and only one of them has a suggestion. Many are contests, exhibitions or awards, which the topic list
does not cover.

Put each decision in `scripts/tag_fixes.py`, then run `python -m scripts.tag_schemes`, which applies it. The audit does not ask
about that field again.

## Limits

- The rules know English and a few Hindi words in Latin letters. They find contradictions in wording, not every wrong value. No
  person has checked the schemes that were not flagged.
- 8 schemes have no review flag. They were entered by hand and are treated as reviewed.
- **Only this local database was changed.** Other databases need the steps below, and the LLM may answer differently there, so
  its changes need checking again.
- Search results cached in Redis can be up to 10 minutes old after a change.

## Reproduce

```
python -m scripts.audit_specs                    # -v prints every finding
python -m scripts.repair_specs                   # dry run; --apply writes
python -m scripts.tag_schemes --fill --codes ... # codes from: python -m scripts.audit_specs --codes
python -m scripts.eval_search
python -m pytest tests/test_spec_repair.py
```

Get the codes before running the repairs: a repaired scheme is no longer flagged.
