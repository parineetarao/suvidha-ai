# Task 2: audience model for every kind of user

Measured 2026-12-08 on `integration/search`, 515 published schemes, default `SMART_SEARCH_*`
settings, as in the baseline.

| Metric | Before | After |
|---|---|---|
| Eval cases passed | 38 of 60 | **56 of 60** |
| Cases that passed before and fail now | | 0 |
| Median results per query | 9 | 9.5 |
| Queries with more than 40 results | 10 | 8 |
| Queries with no results | 5 | 2 (both are meant to be empty) |
| Unit tests | 120 | 182, all passing |

"Before" was measured again on the starting commit and matches `baseline.md`.

## Problems confirmed with explain.py before the fix

| Problem | Evidence |
|---|---|
| Schemes for a special class shown to everyone | "20 year old engineering girl student": `spis` (HIV-affected children) 6th and `rtfwesw-sw` (wards of ex-servicemen) 15th, both with no unknown core criterion |
| Vague life-stage queries | "I am a boy" returned **0** results; `nmmss` scored 2 because the unknown occupation cost 22 points. "I am a girl" included `btlpdfp`, a post-doctoral fellowship |
| No place for conditions, needs, religion | "HIV positive, Puducherry" and "electricity bill, Madhya Pradesh" kept only the state and returned 0. "Muslim" was dropped |

## What changed

- **`app/services/vocab.py`** is the only vocabulary. The matcher, the query extraction and both tagging scripts import it.
  Groups added from the most frequent `other_conditions`: fisher family, labour board member, transport worker,
  government employee, nomadic tribe, Brahmin community, ex-convict, crime victim.
- **Profile:** `special_groups`, `conditions`, `household_needs` and `religion`. Cached profiles carry a version, so
  profiles from the old prompt are not reused.
- **`evaluate()`:** an unmentioned special group or condition is an unknown core criterion and sets `targeted_unknown`.
  Widow, disabled and transgender schemes are treated the same way. BPL is not, because people often leave it out.
- **New `targeted` gate** hides those schemes unless the query mentions the group or condition.
- **`audience_fit()`** replaces `stage_plausible()`. Children and young people are assumed to be students at levels that
  fit their age: no doctoral level up to 25, no postgraduate level under 21. A stated level always wins.
- **Ordering:** schemes that fit a child, young or senior life stage rank higher, so "I am a girl" now starts with
  Pragati Scholarship and Sukanya Samriddhi instead of Namo Drone Didi.
- **Specific queries:** the extractor's guess "adult" no longer counts as a stated fact. This brought back the widow
  pension for "I am a widow from Maharashtra".

### Interpretations to check

- **"Unless the query mentions that topic":** only gas, electricity, water/toilet and ration count. A broad topic such as
  "loan" does not, or every loan query would again show loans for sanitation workers and journalists.
- **Religion and caste:** someone who states only a minority religion does not see SC, ST or OBC schemes, as the task
  asks. A Muslim user who is also OBC has to say so.
- **Transgender users** see transgender schemes first, then gender-neutral ones, and no women-only or men-only schemes.
  Whether a transgender woman should also see women's schemes such as `mmlby` is still open (see `baseline.md`).

## Tagging run (tags_v=2)

515 of 515 published schemes are tagged. 149 are restricted to a special group or a condition. The run continued after
rate limits and overloads, and the second run picked up the 6 schemes the first had missed. Topics, levels and fields
from version 1 were kept; a comparison with a backup shows that no older field changed on any scheme.

The LLM tags were not accurate enough alone. A wrong restricting tag hides a scheme, so the tagged groups were compared
with the start of each scheme's eligibility text (the full text only for doubtful ones):

- The first pass missed about 17 schemes whose text names a group. `--recheck` asks again about such schemes.
- `scripts/tag_fixes.py` holds 16 corrections with reasons, for example PM-DAKSH, which is open to SC, OBC, EWS,
  nomadic tribes **or** sanitation workers. Every tagging run applies them.

```
target gender
  female                      64
  transgender                 10
  male                        1
special_groups
  construction_worker_family  45
  fisher_family               16
  artist                      14
  labour_board_member         12
  ex_serviceman_family        8
  nomadic_tribe               7
  minority_religion           5
  sportsperson                5
  brahmin_community           5
  sanitation_worker_family    4
  journalist                  4
  orphan                      3
  single_woman                3
  freedom_fighter_family      2
  domestic_violence_survivor  2
  destitute                   2
  government_employee_family  2
  transport_worker_family     1
  ex_convict_family           1
  crime_victim                1
  hiv_positive                0
  cancer_patient              0
  dialysis_patient            0
  tb_patient                  0
  mental_illness              0
  acid_attack_survivor        0
  trafficking_survivor        0
  refugee                     0
  single_mother               0
  beedi_worker_family         0
  (none)                      374
conditions
  cancer                      4
  hiv                         2
  heart_disease               2
  developmental_disability    2
  kidney_disease              1
  mental_illness              1
  rare_disease                1
  tuberculosis                0
  leprosy                     0
  blood_disorder              0
  (none)                      505
household_needs
  loan                        22
  cash_transfer               17
  housing                     16
  ration_food                 6
  electricity                 2
  water_sanitation            2
  lpg                         1
  insurance                   0
  (none)                      456
```

Medical groups such as `cancer_patient` show 0 because the model recorded them as `conditions`; the matcher treats the
two as the same fact.

## The 4 cases that still fail

All four come from topic or level tags of version 1, which this task did not re-extract.

| Query | Wrong tag |
|---|---|
| I am a boy studying in class 8 | `mapvmy` needs class 10 passed but is tagged primary and secondary |
| I am an SC student in class 12 | `icar-pms-scstc` is for agriculture degrees but is also tagged higher secondary |
| 30 year old Muslim man from Bihar, start a business | `mauyb` is a business loan but has no loan topic |
| Class 10 student with 60% disability | `post-dis` starts at class 11 but is also tagged secondary |

## Limits

- **The same 60 cases guided the work**, so 56 of 60 overstates quality on new queries. Queries outside the set were
  read by hand (boy, man, kid, orphan, journalist, dialysis, Sikh student, ex-serviceman's child, violence survivor).
- **Profiles were extracted again** with the new prompt, so before and after differ in prompt, data and code together.
- **Vague queries return more:** "I am a girl" went from 29 to 79 results, "I am a farmer" from 43 to 57. Student and
  open-to-all schemes are now included, as asked, with weaker matches at the end of the list.
- **Data gaps:** no published scheme is specifically for TB, leprosy, refugees, acid attack survivors or toilets, so those
  users see only general schemes ("I need a toilet" returns two tap-water schemes).
- **Languages:** the word patterns cover English, Hindi and Marathi; other languages depend on the LLM profile. One Tamil
  (cancer) and one Bengali (orphan girl) query gave the right first result.

## Reproduce

```
python -m scripts.tag_schemes             # resumes; applies tag_fixes.py
python -m scripts.tag_schemes --recheck
python -m scripts.data_stats
python -m scripts.eval_search
python -m pytest
```

## All cases

| Query | Before | After | Results before | Results after |
|---|---|---|---|---|
| ladki bahin yojana | PASS | PASS | 35 | 6 |
| atal pension yojana | PASS | PASS | 11 | 8 |
| I am a farmer | PASS | PASS | 43 | 57 |
| I am a 65 year old widow from Maharashtra, my family is below poverty line | PASS | PASS | 8 | 9 |
| I am a girl | PASS | PASS | 29 | 79 |
| I am a 20 year old engineering girl student | FAIL | PASS | 36 | 36 |
| I am a girl looking for internships | FAIL | PASS | 1 | 6 |
| I am a 46 year old professor in Maharashtra | PASS | PASS | 1 | 4 |
| my name is Rahul Sharma | PASS | PASS | 0 | 0 |
| नमस्ते | PASS | PASS | 0 | 0 |
| I am a girl looking for scholarships | FAIL | PASS | 84 | 52 |
| I am a boy studying in class 8 | FAIL | FAIL | 32 | 26 |
| I am a 19 year old boy studying BTech | FAIL | PASS | 25 | 25 |
| I am a 30 year old unemployed man from Maharashtra | PASS | PASS | 1 | 6 |
| I am a 35 year old man living in a village in Bihar and I need work | PASS | PASS | 5 | 5 |
| I am a transgender person | PASS | PASS | 9 | 16 |
| I am a 25 year old transgender person from Rajasthan and I want to start a business | PASS | PASS | 5 | 7 |
| I am a 30 year old transgender woman from Maharashtra (review) | PASS | PASS | 1 | 6 |
| I am an SC student in class 12 | FAIL | FAIL | 54 | 49 |
| I am a 25 year old SC youth looking for skill training | PASS | PASS | 20 | 16 |
| I belong to a scheduled tribe and I am studying BA | FAIL | PASS | 38 | 40 |
| I belong to a particularly vulnerable tribal group and I need a house | PASS | PASS | 9 | 8 |
| I am an OBC student in class 9 in a government school, my family income is 2 lakh | PASS | PASS | 37 | 32 |
| I am a Muslim student doing a PhD | FAIL | PASS | 46 | 33 |
| I am a 30 year old Muslim man from Bihar and I want to start my own business | FAIL | FAIL | 4 | 3 |
| I am a BSc physics student | FAIL | PASS | 47 | 39 |
| I am an LLB student looking for an internship | PASS | PASS | 5 | 5 |
| I am an MBA student looking for an internship | PASS | PASS | 3 | 3 |
| I am an MBBS student and I need an education loan | FAIL | PASS | 58 | 15 |
| I am a 28 year old PhD scholar in sociology | FAIL | PASS | 38 | 43 |
| I am an ST student doing BSc agriculture | PASS | PASS | 36 | 40 |
| I am an ITI student from Maharashtra (review) | PASS | PASS | 3 | 6 |
| I have cancer and my family is below poverty line | FAIL | PASS | 16 | 17 |
| I am HIV positive and I live in Puducherry | FAIL | PASS | 0 | 5 |
| My father needs surgery, we live in Delhi and our family income is 2 lakh | PASS | PASS | 5 | 2 |
| My 8 year old son has heart disease, we are a BPL family in Madhya Pradesh | PASS | PASS | 6 | 3 |
| I have a rare disease and live in Haryana, my family income is 2 lakh | PASS | PASS | 5 | 2 |
| I am 5 months pregnant | PASS | PASS | 19 | 5 |
| I am a woman from a BPL family and I need a gas connection | FAIL | PASS | 41 | 1 |
| We live in a kutcha house in a village, we are below poverty line and need a house | FAIL | PASS | 11 | 7 |
| I am SC from Maharashtra, I own land and need a house, my income is 90000 a year | PASS | PASS | 1 | 2 |
| I need help paying my electricity bill in Madhya Pradesh (review) | FAIL | PASS | 0 | 1 |
| I am a 30 year old small farmer with 1 acre of land in Maharashtra | PASS | PASS | 7 | 11 |
| मैं एक किसान हूँ | PASS | PASS | 43 | 57 |
| I am a fisherman from Goa | PASS | PASS | 5 | 9 |
| I am a construction worker from Haryana | PASS | PASS | 4 | 9 |
| I am a street vendor and I need a loan | FAIL | PASS | 16 | 11 |
| I am a 40 year old carpenter | PASS | PASS | 7 | 16 |
| I am a woman and I need a loan to start a business | PASS | PASS | 22 | 16 |
| I am a 62 year old folk artist and I earn 3000 rupees a month | PASS | PASS | 16 | 16 |
| I am a widow from Maharashtra | FAIL | PASS | 2 | 10 |
| मी ४५ वर्षांची विधवा आहे, महाराष्ट्रात राहते आणि आमचे कुटुंब दारिद्र्यरेषेखाली आहे | PASS | PASS | 7 | 10 |
| मी महाराष्ट्रातील गृहिणी आहे | FAIL | PASS | 0 | 8 |
| मैं इंजीनियरिंग की छात्रा हूँ | FAIL | PASS | 51 | 61 |
| I am a 35 year old from Punjab with 80% disability | PASS | PASS | 6 | 11 |
| I am a class 10 student with 60% disability, family income 1.5 lakh | FAIL | FAIL | 45 | 40 |
| I am a diploma engineering student with 50% disability | PASS | PASS | 37 | 55 |
| मैं विकलांग हूँ (review) | PASS | PASS | 38 | 39 |
| I am a 70 year old man from Maharashtra, below poverty line | PASS | PASS | 4 | 5 |
| मैं 68 साल का हूँ, सिक्किम में रहता हूँ और हमारा परिवार गरीबी रेखा से नीचे है | PASS | PASS | 8 | 5 |
