# Task 3: result selection and ranking

Measured 2026-12-08 on `integration/search`, 515 published schemes. "Before" is the code at the end of task 2, run on the
same 100 cases with the same LLM profiles and uncorrected scheme data.

| | Before | New code, old data | New code, 15 schemes corrected |
|---|---|---|---|
| All eval cases | 80 of 100 | 91 of 100 | **100 of 100** |
| Earlier 60 cases | 56 | 57 | 60 |
| New vague cases (20) | 8 | 17 | 20 |
| New specific cases (20) | 16 | 17 | 20 |
| Median results, new vague / specific | 9 / 8.5 | 15 / 6 | 15 / 5 |

No case that passed before fails now. The last column also includes one code change, reading "my daughter" as a girl, which
fixed one case. Only the new code is checked for treating a query as vague or specific.

**100 of 100 overstates quality.** Expectations were written from the eligibility texts, but the last fixes were made after
seeing these cases fail. "New code, old data" is the fairer number: for the 40 new cases it was their first full run, although
five of the queries had been used while tuning. See "Limits".

| Demo query | Results before | Results after |
|---|---|---|
| I am a girl | 79 | 103 |
| I am a boy | 46 | 80 |
| I am a transgender person | 16 | 9 |
| I am an SC student | 83 | 67 |
| I need a house | 6 | 9 |
| I am a 20 year old engineering girl student from Maharashtra | 11 | 7 |

## How results are chosen

1. **Every published scheme is evaluated.** The pool limit and the minimum confidence are gone.
2. **Tier:** 1 built for you (all criteria on who it is for are confirmed), 2 likely relevant, 3 open to all (only when its
   topic was asked for). Order: tier, confidence, featured, semantic rank. Confidence no longer contains semantic closeness.
3. **Mode:** a query is *specific* when it gives the state, the age (or level of study), and at least two independent facts
   about the person. Then no unconfirmed core criterion is accepted. The rule is documented in `match_spec.is_specific` and
   replaces `SMART_SEARCH_SPECIFIC_FACTS`.
4. **Topics:** words for seven common topics are recognised in all ten languages when the LLM returns no topic. An internship
   query also finds apprenticeships tagged as skill training. "Health insurance" must be both health and insurance.
5. **Families:** with no state, at most two versions of a scheme, national and featured first, plus the number left out. With
   a state, its own version and national ones.
6. **Nothing to search for:** a place or an income alone returns `[]`, and `/understand` answers `needs_details`.

Rules added after reading full result lists: students who name no topic do not get shop loans or cattle sheds; "I need a
house" does not return hostels; for a "girl" or "boy", a minimum age of 18 or more counts as unconfirmed.

## API

- `POST /schemes/smart-search`: new reason factors `tier` (`built_for_you`, `likely_relevant`, `open_to_all`) and
  `other_state_versions` (translated sentence). Schemes found by name have no tier.
- `POST /schemes/refine` (same body as smart-search): `mode`, `total`, a translated `hint`, and up to 3 `facts` with `key`,
  translated `label` and the number of results that depend on each. This is the hint for vague queries, because the
  smart-search response is a plain list.
- `POST /schemes/understand` **was broken**: every real query raised a `NameError` (HTTP 500), because the end of another
  handler had replaced its return. It now returns `intent`, `message`, `profile` and `chips`.

## Performance

Full requests in English, with the profile already extracted and the result cache off: median 0.09 s, slowest 0.30 s over
86 queries. The first request after a start took 0.32 s, not counting the model load. A query never seen before also waits
for the LLM, and so does the first use of a phrase in another language (`/refine` in Hindi: 11 s the first time).

The catalogue reloads when the number of published schemes or the latest `updated_at` changes. An UPDATE typed by hand in SQL
must set `updated_at`. Redis results can still be up to 10 minutes old, as before.

Log line per query:

```
smart-search 'I am a girl': n_facts=2 mode=vague topics=[] named=0 t1=12 t2=91 t3=0 | excluded=47 off_topic=0 gated=365 other_versions=0 returned=103
```

## Scheme data corrected

15 schemes, through `scripts/tag_fixes.py` (each with its reason), applied to the local database only. Another database gets
them from `python -m scripts.tag_schemes`.

- 10 lacked the caste or minority group they are for, such as "Pre-Matric Scholarship for Backward Class Students".
- `mapvmy`, `icar-pms-scstc`, `post-dis` and `fatssfshsa` had wrong education levels. The first three caused failures in task 2.
- `pm_ujjwala` was tagged housing, and `pm-svanidhi` did not say it is for street vendors.
- **`psgs-deg` (Pragati), please confirm:** it was limited to 13 states and UTs. The stored text says all eligible girls from
  those places get the award, and the [AICTE manual](https://www.annamalaiuniversity.ac.in/download/OPERATING%20MANUAL%20Students%20NSP_5th%20Nov%202020.pdf)
  lists awards state by state, so it is now nationwide. This was read from a search summary, not the full manual.

## Decisions for a human

- **Some clear queries return nothing.** "I am a nurse" gives 0 results: no scheme targets nurses, and open-to-all schemes need
  a topic. `/understand` does not report `needs_details` for it, so the UI has no message to show.
- **Open-to-all schemes come last, even famous ones.** Atal Pension is 15th of 15 for "I need a pension", below pensions for
  farmers or silicosis patients. This follows from sorting by tier first.

## Limits

- **Families have no effect yet.** Only two exist in the data (old age and widow pension), with two versions each, so nothing
  is ever left out. The rule is covered by unit tests only.
- **12 more queries were read by hand** and not tuned for. Punjabi, Malayalam and Kannada topic queries gave the right topic.
  Weak: "I want to study abroad" returns 81 education schemes, and "I play football" is not understood as a sportsperson.
- **If the LLM is down**, only topic words and a few words such as "girl" are understood. Other queries now get
  `needs_details`, where the old code showed the 15 semantically closest schemes.
- **The frontend is unchanged.** It does not call `/refine` and shows the new factors as raw text, like `status` today.

## Reproduce

```
python -m scripts.eval_search
python -m scripts.explain "<query>" <scheme_code> ...
python -m pytest                # 248 tests
```

## All cases

| Query | Before | After | Results before | Results after |
|---|---|---|---|---|
| ladki bahin yojana | PASS | PASS | 6 | 11 |
| atal pension yojana | PASS | PASS | 8 | 15 |
| I am a farmer | PASS | PASS | 57 | 44 |
| I am a 65 year old widow from Maharashtra, my family is below poverty line | PASS | PASS | 9 | 7 |
| I am a girl | PASS | PASS | 79 | 103 |
| I am a 20 year old engineering girl student | PASS | PASS | 36 | 44 |
| I am a girl looking for internships | PASS | PASS | 6 | 7 |
| I am a 46 year old professor in Maharashtra | PASS | PASS | 4 | 1 |
| my name is Rahul Sharma | PASS | PASS | 0 | 0 |
| नमस्ते | PASS | PASS | 0 | 0 |
| I am a girl looking for scholarships | PASS | PASS | 52 | 55 |
| I am a boy studying in class 8 | FAIL | PASS | 26 | 43 |
| I am a 19 year old boy studying BTech | PASS | PASS | 25 | 36 |
| I am a 30 year old unemployed man from Maharashtra | PASS | PASS | 6 | 1 |
| I am a 35 year old man living in a village in Bihar and I need work | PASS | PASS | 5 | 4 |
| I am a transgender person | PASS | PASS | 16 | 9 |
| I am a 25 year old transgender person from Rajasthan and I want to start a business | PASS | PASS | 7 | 9 |
| I am a 30 year old transgender woman from Maharashtra | PASS | PASS | 6 | 3 |
| I am an SC student in class 12 | FAIL | PASS | 49 | 46 |
| I am a 25 year old SC youth looking for skill training | PASS | PASS | 16 | 17 |
| I belong to a scheduled tribe and I am studying BA | PASS | PASS | 40 | 33 |
| I belong to a particularly vulnerable tribal group and I need a house | PASS | PASS | 8 | 7 |
| I am an OBC student in class 9 in a government school, my family income is 2 lakh | PASS | PASS | 32 | 34 |
| I am a Muslim student doing a PhD | PASS | PASS | 33 | 33 |
| I am a 30 year old Muslim man from Bihar and I want to start my own business | FAIL | PASS | 3 | 3 |
| I am a BSc physics student | PASS | PASS | 39 | 37 |
| I am an LLB student looking for an internship | PASS | PASS | 5 | 6 |
| I am an MBA student looking for an internship | PASS | PASS | 3 | 4 |
| I am an MBBS student and I need an education loan | PASS | PASS | 15 | 31 |
| I am a 28 year old PhD scholar in sociology | PASS | PASS | 43 | 31 |
| I am an ST student doing BSc agriculture | PASS | PASS | 40 | 32 |
| I am an ITI student from Maharashtra | PASS | PASS | 6 | 2 |
| I have cancer and my family is below poverty line | PASS | PASS | 17 | 11 |
| I am HIV positive and I live in Puducherry | PASS | PASS | 5 | 1 |
| My father needs surgery, we live in Delhi and our family income is 2 lakh | PASS | PASS | 2 | 4 |
| My 8 year old son has heart disease, we are a BPL family in Madhya Pradesh | PASS | PASS | 3 | 3 |
| I have a rare disease and live in Haryana, my family income is 2 lakh | PASS | PASS | 2 | 4 |
| I am 5 months pregnant | PASS | PASS | 5 | 5 |
| I am a woman from a BPL family and I need a gas connection | PASS | PASS | 1 | 1 |
| We live in a kutcha house in a village, we are below poverty line and need a house | PASS | PASS | 7 | 9 |
| I am SC from Maharashtra, I own land and need a house, my income is 90000 a year | PASS | PASS | 2 | 2 |
| I need help paying my electricity bill in Madhya Pradesh | PASS | PASS | 1 | 2 |
| I am a 30 year old small farmer with 1 acre of land in Maharashtra | PASS | PASS | 11 | 7 |
| मैं एक किसान हूँ | PASS | PASS | 57 | 44 |
| I am a fisherman from Goa | PASS | PASS | 9 | 5 |
| I am a construction worker from Haryana | PASS | PASS | 9 | 4 |
| I am a street vendor and I need a loan | PASS | PASS | 11 | 26 |
| I am a 40 year old carpenter | PASS | PASS | 16 | 6 |
| I am a woman and I need a loan to start a business | PASS | PASS | 16 | 26 |
| I am a 62 year old folk artist and I earn 3000 rupees a month | PASS | PASS | 16 | 14 |
| I am a widow from Maharashtra | PASS | PASS | 10 | 7 |
| मी ४५ वर्षांची विधवा आहे, महाराष्ट्रात राहते आणि आमचे कुटुंब दारिद्र्यरेषेखाली आहे | PASS | PASS | 10 | 7 |
| मी महाराष्ट्रातील गृहिणी आहे | PASS | PASS | 8 | 3 |
| मैं इंजीनियरिंग की छात्रा हूँ | PASS | PASS | 61 | 51 |
| I am a 35 year old from Punjab with 80% disability | PASS | PASS | 11 | 7 |
| I am a class 10 student with 60% disability, family income 1.5 lakh | FAIL | PASS | 40 | 69 |
| I am a diploma engineering student with 50% disability | PASS | PASS | 55 | 55 |
| मैं विकलांग हूँ | PASS | PASS | 39 | 34 |
| I am a 70 year old man from Maharashtra, below poverty line | PASS | PASS | 5 | 3 |
| मैं 68 साल का हूँ, सिक्किम में रहता हूँ और हमारा परिवार गरीबी रेखा से नीचे है | PASS | PASS | 5 | 3 |
| I am a boy | PASS | PASS | 46 | 80 |
| I am a woman | PASS | PASS | 38 | 35 |
| I am an SC student | FAIL | PASS | 83 | 67 |
| I need a house | FAIL | PASS | 6 | 9 |
| I need a loan | FAIL | PASS | 9 | 40 |
| I need health insurance | FAIL | PASS | 14 | 4 |
| I am looking for an internship | FAIL | PASS | 0 | 7 |
| I need a pension | FAIL | PASS | 8 | 15 |
| I am a senior citizen | PASS | PASS | 9 | 6 |
| I am a widow | PASS | PASS | 45 | 43 |
| I am a person with disability | PASS | PASS | 39 | 34 |
| I am an unemployed youth | PASS | PASS | 11 | 12 |
| I am a tribal farmer | PASS | PASS | 65 | 52 |
| I am a street vendor | FAIL | PASS | 16 | 3 |
| मुझे पेंशन चाहिए | FAIL | PASS | 8 | 15 |
| எனக்கு கல்வி உதவித்தொகை வேண்டும் | FAIL | PASS | 7 | 65 |
| నాకు ఇంటర్న్‌షిప్ కావాలి | FAIL | PASS | 0 | 7 |
| আমার একটি বাড়ি দরকার | PASS | PASS | 6 | 9 |
| મારે લોન જોઈએ છે | FAIL | PASS | 9 | 40 |
| I live in Maharashtra | FAIL | PASS | 4 | 0 |
| I am a 20 year old engineering girl student from Maharashtra | FAIL | PASS | 11 | 7 |
| I am a 19 year old SC boy studying BA in Madhya Pradesh, my family income is 1 lakh | PASS | PASS | 14 | 10 |
| I am a 30 year old woman from Odisha and our family income is 1 lakh a year | PASS | PASS | 7 | 3 |
| I am a 35 year old married housewife from Madhya Pradesh | PASS | PASS | 8 | 2 |
| I am a 40 year old woman from West Bengal, my income is 60000 a year | PASS | PASS | 9 | 5 |
| I am a 25 year old unemployed SC man from Haryana | PASS | PASS | 9 | 5 |
| I am a 62 year old man, a small farmer from Rajasthan | PASS | PASS | 9 | 8 |
| I am a 30 year old transgender person from Rajasthan and my income is 1 lakh a year | PASS | PASS | 8 | 4 |
| I am a 45 year old widow from Madhya Pradesh, we are below poverty line | PASS | PASS | 11 | 8 |
| I am a 30 year old man from Haryana with 60% disability and I want to start a small business | PASS | PASS | 5 | 4 |
| I am a 16 year old SC girl in class 11 in Madhya Pradesh | PASS | PASS | 12 | 10 |
| I am a 12 year old boy studying in class 7 in a government school in Madhya Pradesh | PASS | PASS | 8 | 6 |
| I am a 28 year old unemployed man from Tamil Nadu and I want to start a business | FAIL | PASS | 5 | 5 |
| I am a 35 year old male construction worker from Delhi | PASS | PASS | 5 | 1 |
| I am a 40 year old tribal farmer from Gujarat | PASS | PASS | 26 | 21 |
| My daughter is 8 years old, we live in Uttar Pradesh and our family income is 1 lakh | FAIL | PASS | 5 | 5 |
| I am a 17 year old boy in class 12 from Rajasthan | PASS | PASS | 5 | 4 |
| I am a 32 year old Muslim woman from Gujarat and I need a loan | FAIL | PASS | 8 | 5 |
| मैं 22 साल की अनुसूचित जाति की छात्रा हूँ, बिहार में रहती हूँ और बीए कर रही हूँ | PASS | PASS | 15 | 10 |
| मी २५ वर्षांची महिला आहे, महाराष्ट्रात राहते आणि माझे वार्षिक उत्पन्न १ लाख आहे | PASS | PASS | 14 | 14 |
