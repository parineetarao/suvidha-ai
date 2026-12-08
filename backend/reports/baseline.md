# Search quality baseline

Measured 2026-12-07 on `integration/search`, before any search fix, on 515 published schemes with default
`SMART_SEARCH_*` settings (`SMART_SEARCH_POOL=700`).

| Metric | Value |
|---|---|
| Eval cases passed | **38 of 60** |
| Seed cases passed | 7 of 9 |
| Median results per query | 9 |
| Queries with more than 40 results | 10 |
| Queries with no results | 5 (2 are meant to be empty) |

Reproduce:

```
python -m scripts.data_stats
python -m scripts.eval_search
python -m scripts.explain "<query>" <scheme_code> ...
```

The numbers depend on the LLM profiles stored in `profile_cache.json`, which is not in git. On another machine the
profiles are extracted again and can differ (see "Limits of this baseline").

## Why cases fail

A case can have more than one cause.

| | Cause | Failing cases |
|---|---|---|
| A | Special requirements exist only as free text in `other_conditions`, which lowers the score but never hides a scheme | 14 |
| B | An unconfirmed core criterion (disability, transgender, widow, occupation) is tolerated once other criteria match, or the topic does | 8 |
| C | The profile cannot hold what the user said: minority, medical condition, household need, feminine words | 5 |
| D | Wrong or missing tags on the scheme | 4 |
| E | The `confidence < 15` cutoff drops relevant schemes | 1 |
| F | With 4 or more facts, one unknown core criterion is enough to hide a scheme | 1 |

B and F are the same rule at two settings: too loose below 4 facts, too strict from 4 facts on.

## Failing cases

| Query | Problem | Root cause |
|---|---|---|
| I am a 20 year old engineering girl student | `spis` (6th), `rtfwesw-sw` (15th) shown | A: student, field and level match. "Child affected by Sero Positive illness" and "ward of ex-serviceman" are free text. |
| I am a girl looking for internships | `tnsfdcis`, `ncessis` missing | E: tags and topic are right and the gates pass. Unknown occupation (-22), level, field and other conditions bring confidence to 11 and 7. |
| I am a girl looking for scholarships | `btlpdfp` (66th) shown | A: PhD and career break are free text. B: "unemployed" is unconfirmed but tolerated. |
| I am a boy studying in class 8 | `mapvmy` (5th), `spis`, `rtfwesw-sw` shown | A for `spis` and `rtfwesw-sw`. D: `mapvmy` needs class 10 passed but is tagged primary and secondary. |
| I am a 19 year old boy studying BTech | `spis` (3rd), `rtfwesw-sw` (14th) shown | A |
| I am an SC student in class 12 | `icar-pms-scstc` (1st), `pmsscpecp` (4th), `rtfwesw-sw` shown | D: `icar-pms-scstc` is for agriculture degrees but is also tagged higher secondary. A: parent's occupation and ex-serviceman's ward are free text. |
| I belong to a scheduled tribe and I am studying BA | `bse-g` (16th), `rtfwesw-sw` (18th) shown | A: "Brahmin community" is free text, so it does not conflict with ST. |
| I am a Muslim student doing a PhD | `post-st` (13th), `tuk-chterts`, `spmsd` shown | C: the extraction prompt does not offer "Minority", so the category is empty. B: caste, transgender and disability are unconfirmed but tolerated. `manf` is only 24th. |
| I am a 30 year old Muslim man from Bihar and I want to start my own business | `mauyb` missing | D: tagged employment and cash assistance, not loan, so it is off topic. C: with the tag fixed, the missing minority category would still block it. |
| I am a BSc physics student | `post-dis` (9th), `sts` (13th), `rtfwesw-sw` shown | B: disability and transgender tolerated. A: `rtfwesw-sw`. |
| I am an MBBS student and I need an education loan | `spmsd` (3rd), `sts`, `rtfwesw-sw`, `sfsa` shown | B: disability, transgender and gender tolerated. A: `rtfwesw-sw`. "education" also expands to "scholarship", giving 58 results. |
| I am a 28 year old PhD scholar in sociology | `pmsscpecp` (14th), `rsds` (15th) shown | B: caste and disability tolerated. A: parent's occupation is free text. |
| I have cancer and my family is below poverty line | `mbhuy` (4th), `cmhtp-crwtp-smile`, `pknsjbf`, `cmfccs` shown | B: child age, transgender and government employee tolerated because the health topic matches. A: journalist and heart disease are free text. |
| I am HIV positive and I live in Puducherry | `haps` missing, 0 results | C: the profile keeps only the state. No field holds a medical condition and no topic was set, so the audience gate removes everything. |
| I am a woman from a BPL family and I need a gas connection | `ignwpsm` (4th), `hmcpf`, `fae-c` shown | B: widow status tolerated. A: cancer patient and ex-convict are free text. The need itself (gas) has no topic, giving 41 results. |
| We live in a kutcha house in a village, we are below poverty line and need a house | `v-vhcs` (4th), `faishl` (8th) shown | B: fisherman and ex-serviceman tolerated because the housing topic matches. A: war widow or war disabled is free text. |
| I need help paying my electricity bill in Madhya Pradesh (review) | `sbbs` missing, 0 results | C: no topic covers household utilities, so only the state remains and the audience gate removes everything. |
| I am a street vendor and I need a loan | `gbs` (6th), `fsl`, `spebj` shown | A: sanitation worker, study abroad and journalist are free text; the loan topic alone lets them in. |
| I am a widow from Maharashtra | `ignwpsm` missing | F: age group, gender, state and widow make 4 facts, so the unknown BPL status hides the widow pension. |
| मी महाराष्ट्रातील गृहिणी आहे | `mmlby` missing, 0 results | C: extracted as "homemaker" without gender. The code infers female only from "housewife" or गृहिणी in the extracted occupation, which the prompt asks for in English. |
| मैं इंजीनियरिंग की छात्रा हूँ | `spis` (5th) shown | A. The feminine छात्रा is also lost (gender is empty), which did not cause this failure. |
| I am a class 10 student with 60% disability, family income 1.5 lakh | `post-dis` is 1st | D: the scheme starts at class 11 but is also tagged secondary. |

## Data findings

- `other_conditions` has 1,067 distinct phrases across 494 schemes, and the most common appears only 8 times. Cause A
  needs a fixed vocabulary of special beneficiary groups; matching these phrases directly will not work.
- `pmkvy`, a featured scheme, is never recommended except by name: its spec says "eligibility not stated", so it counts
  as having no usable eligibility. `tgspces` is the only other one.
- Open-to-all schemes such as `pmjdy` have no core criterion, so they appear only when a topic matches or the query has
  no facts. `pmjdy` has no topic.
- Names and specs mostly agree. In the mismatch list at the end, `ksy` (Kanya Sumangala Yojana) looks like a real gap;
  several others are correct as they are, such as hostels for boys and girls.

## Cases that need a human decision

| Query | Result | Decide |
|---|---|---|
| I am a 30 year old transgender woman from Maharashtra | PASS | Should women-only schemes such as `mmlby` be shown too? |
| I am an ITI student from Maharashtra | PASS | `vtvscsgit` needs VJNT/SBC. Is `naps` alone the right answer? |
| I need help paying my electricity bill in Madhya Pradesh | FAIL | `sbbs` is only for registered labourers. Show it to everyone who asks? |
| मैं विकलांग हूँ | PASS | `nhis` covers only some disabilities. Show it when the type is unknown? |

## Limits of this baseline

- **Order is not checked**, except for the first result of name searches. "I am a girl" passes although Namo Drone Didi
  is 1st and Sukanya Samriddhi 2nd: the unknown age costs Sukanya 22 points and Drone Didi 5.
- **Passing does not mean clean.** `must_exclude` names a few clear mistakes per query, not every wrong result.
- **Profiles vary.** For "looking for scholarships" the LLM set `is_student`, for "looking for internships" it did not.
  That one field decides between 84 results and about 14 for the scholarship query.
- **Languages:** cases cover English, Hindi and Marathi only, not the other seven.

## Full eval output

```
PASS        35 results  [name search] ladki bahin yojana
PASS        11 results  [name search] atal pension yojana
PASS        43 results  [farmer] I am a farmer
PASS         8 results  [widow] I am a 65 year old widow from Maharashtra, my family is below poverty line
PASS        29 results  [girl] I am a girl
FAIL        36 results  [student] I am a 20 year old engineering girl student
            - unwanted spis at position 6
            - unwanted rtfwesw-sw at position 15
FAIL         1 results  [girl] I am a girl looking for internships
            - missing tnsfdcis
            - missing ncessis
PASS         1 results  [worker] I am a 46 year old professor in Maharashtra
PASS         0 results  [no request] my name is Rahul Sharma
PASS         0 results  [no request] नमस्ते
FAIL        84 results  [girl] I am a girl looking for scholarships
            - unwanted btlpdfp at position 66
FAIL        32 results  [boy] I am a boy studying in class 8
            - unwanted spis at position 17
            - unwanted rtfwesw-sw at position 18
            - unwanted mapvmy at position 5
FAIL        25 results  [boy] I am a 19 year old boy studying BTech
            - unwanted spis at position 3
            - unwanted rtfwesw-sw at position 14
PASS         1 results  [man] I am a 30 year old unemployed man from Maharashtra
PASS         5 results  [man] I am a 35 year old man living in a village in Bihar and I need work
PASS         9 results  [transgender] I am a transgender person
PASS         5 results  [transgender] I am a 25 year old transgender person from Rajasthan and I want to start a business
PASS         1 results  [transgender] I am a 30 year old transgender woman from Maharashtra  (needs human review)
FAIL        54 results  [SC] I am an SC student in class 12
            - unwanted icar-pms-scstc at position 1
            - unwanted pmsscpecp at position 4
            - unwanted rtfwesw-sw at position 22
PASS        20 results  [SC] I am a 25 year old SC youth looking for skill training
FAIL        38 results  [ST] I belong to a scheduled tribe and I am studying BA
            - unwanted rtfwesw-sw at position 18
            - unwanted bse-g at position 16
PASS         9 results  [ST] I belong to a particularly vulnerable tribal group and I need a house
PASS        37 results  [OBC] I am an OBC student in class 9 in a government school, my family income is 2 lakh
FAIL        46 results  [minority] I am a Muslim student doing a PhD
            - unwanted post-st at position 13
            - unwanted tuk-chterts at position 20
            - unwanted spmsd at position 21
FAIL         4 results  [minority] I am a 30 year old Muslim man from Bihar and I want to start my own business
            - missing mauyb
FAIL        47 results  [student] I am a BSc physics student
            - unwanted rtfwesw-sw at position 16
            - unwanted sts at position 13
            - unwanted post-dis at position 9
PASS         5 results  [student] I am an LLB student looking for an internship
PASS         3 results  [student] I am an MBA student looking for an internship
FAIL        58 results  [student] I am an MBBS student and I need an education loan
            - unwanted rtfwesw-sw at position 15
            - unwanted sts at position 10
            - unwanted spmsd at position 3
            - unwanted sfsa at position 21
FAIL        38 results  [student] I am a 28 year old PhD scholar in sociology
            - unwanted rsds at position 15
            - unwanted pmsscpecp at position 14
PASS        36 results  [student] I am an ST student doing BSc agriculture
PASS         3 results  [student] I am an ITI student from Maharashtra  (needs human review)
FAIL        16 results  [medical] I have cancer and my family is below poverty line
            - unwanted mbhuy at position 4
            - unwanted pknsjbf at position 13
            - unwanted cmfccs at position 16
            - unwanted cmhtp-crwtp-smile at position 6
FAIL         0 results  [medical] I am HIV positive and I live in Puducherry
            - missing haps
PASS         5 results  [medical] My father needs surgery, we live in Delhi and our family income is 2 lakh
PASS         6 results  [medical] My 8 year old son has heart disease, we are a BPL family in Madhya Pradesh
PASS         5 results  [medical] I have a rare disease and live in Haryana, my family income is 2 lakh
PASS        19 results  [maternity] I am 5 months pregnant
FAIL        41 results  [household] I am a woman from a BPL family and I need a gas connection
            - unwanted ignwpsm at position 4
            - unwanted hmcpf at position 8
            - unwanted fae-c at position 17
FAIL        11 results  [household] We live in a kutcha house in a village, we are below poverty line and need a house
            - unwanted v-vhcs at position 4
            - unwanted faishl at position 8
PASS         1 results  [household] I am SC from Maharashtra, I own land and need a house, my income is 90000 a year
FAIL         0 results  [household] I need help paying my electricity bill in Madhya Pradesh  (needs human review)
            - missing sbbs
PASS         7 results  [farmer] I am a 30 year old small farmer with 1 acre of land in Maharashtra
PASS        43 results  [farmer] मैं एक किसान हूँ
PASS         5 results  [fisherman] I am a fisherman from Goa
PASS         4 results  [worker] I am a construction worker from Haryana
FAIL        16 results  [worker] I am a street vendor and I need a loan
            - unwanted fsl at position 11
            - unwanted spebj at position 12
            - unwanted gbs at position 6
PASS         7 results  [worker] I am a 40 year old carpenter
PASS        22 results  [business] I am a woman and I need a loan to start a business
PASS        16 results  [artist] I am a 62 year old folk artist and I earn 3000 rupees a month
FAIL         2 results  [widow] I am a widow from Maharashtra
            - missing ignwpsm
PASS         7 results  [widow] मी ४५ वर्षांची विधवा आहे, महाराष्ट्रात राहते आणि आमचे कुटुंब दारिद्र्यरेषेखाली आहे
FAIL         0 results  [homemaker] मी महाराष्ट्रातील गृहिणी आहे
            - missing mmlby
FAIL        51 results  [student] मैं इंजीनियरिंग की छात्रा हूँ
            - unwanted spis at position 5
PASS         6 results  [disability] I am a 35 year old from Punjab with 80% disability
FAIL        45 results  [disability] I am a class 10 student with 60% disability, family income 1.5 lakh
            - unwanted post-dis at position 1
PASS        37 results  [disability] I am a diploma engineering student with 50% disability
PASS        38 results  [disability] मैं विकलांग हूँ  (needs human review)
PASS         4 results  [senior] I am a 70 year old man from Maharashtra, below poverty line
PASS         8 results  [senior] मैं 68 साल का हूँ, सिक्किम में रहता हूँ और हमारा परिवार गरीबी रेखा से नीचे है

38 of 60 passed, 22 failed, 0 without a profile
```

## Full data statistics

```
published schemes: 515
match_spec              515  100.0%
usable eligibility      513   99.6%
tags_v                  515  100.0%
gender                   59   11.5%
age bounds              151   29.3%
states                  341   66.2%
categories_any           74   14.4%
flags_all                84   16.3%
occupations_any         287   55.7%
other_conditions        494   95.9%
income_max              113   21.9%
institutional            14    2.7%
no eligibility_text       8    1.6%

topics
  cash_assistance    248
  scholarship        105
  agriculture        72
  education          63
  loan               53
  employment         39
  pension            39
  health             39
  skill_training     36
  housing            32
  marriage           19
  insurance          15
  maternity          8
  internship         6
  (none)             19

levels
  secondary          53
  undergraduate      52
  higher_secondary   50
  postgraduate       42
  primary            39
  doctoral           34
  diploma_iti        26
  (none)             395

fields
  engineering        10
  science            9
  medical            7
  agriculture        7
  arts               7
  vocational         6
  law                5
  sports             5
  management         4
  teaching           1
  (none)             467

40 most frequent other_conditions (1067 distinct)
    8  citizen of india
    6  served the board for at least 90 days in a given year
    5  fishing boat registered under real craft software
    5  complete online registration on ikhedut portal
    5  obtain in-principle approval before purchase
    4  indian citizen
    4  should hold a fishing license
    3  excludes farmers from dang district
    3  disability percentage of 40% or above
    3  traditional fisherman by birth or profession
    3  minimum one-year regular membership
    3  registered on the dbt portal
    2  disability of at least 40%
    2  not a member of any other welfare fund
    2  must be a citizen of india
    2  student and parents must belong to brahmin community
    2  enrolled in praja sadhikara survey
    2  registered with the haryana labour welfare board
    2  located in tribal areas or tribal cultivator residing outside
    2  registered with haryana building & other construction workers welfare board
    2  opened bank account under pradhan mantri jan dhan yojana
    2  should not be receiving pension benefits under any social security scheme
    2  enrolled in a state government-recognized school
    2  must be a sportsperson
    2  must be a pregnant woman
    2  engaged in construction work for at least 90 days in preceding 12 months
    2  registered under telangana building & other construction workers welfare board
    2  not an income taxpayer
    2  provide suitable collateral
    2  belong to vjnt category
    2  national of india
    2  disability percentage 40% or above
    1  resident of gujarat's tribal areas
    1  passed higher secondary certificate (hsc) or equivalent
    1  secured admission in a recognized foreign university
    1  housing loan > 5,00,000 from specified banks in assam
    1  loan sanctioned on or after 1st april 2019
    1  loan accounts not under npa status
    1  first home by the composite family
    1  secured 65% and above marks in 10th standard/matriculation/sslc

name suggests a fact the spec lacks
  gender=female: 4
    famdpwog                 Financial Assistance For The Marriage Of Daughters Of Poor Widows And Orphan Girls
    kshbocwwb                Kanyadaan Scheme (HBOCWWB)
    ksy                      Kanya Sumangala Yojana
    ombgh                    Opening and Maintenance of Boys and Girls Hostels
  flag widow: 3
    faups                    Financial Assistance to Widower and Unmarried Persons Scheme : For Unmarried
    mfpffw                   Monthly/Family Pension for Freedom Fighters and their Widows of Uttarakhand State
    rtfwesw-sw               Reimbursement of Tuition Fees to the Wards of Ex-Servicemen/Widows (Sainik Welfare)
  flag senior_citizen or age_min>=55: 0
  flag disabled: 4
    bsaktpd                  Bihar Shatabdi Asangathit Karyakshetra Kamagaar Evan Shilpakar Samajik Suraksha Yojana: Total P
    mbocwwbdp                Mizoram Building and Other Construction Workers Welfare Board (MBOCWWB): Disability Pension
    sgpd                     Surgical Grant For The Prevention Of Disability
    wbtwssadpd               West Bengal Transport Workers’ Social Security Scheme: Assistance on Death and Permanent Disabl
  occupation student: 4
    fatssfshsa               Financial Assistance to SC Students for Pursuing Higher Studies Abroad
    lascscpt                 Loan Assistance to Scheduled Castes Students for Commercial Pilot Training
    manf                     Maulana Azad National Fellowship For Minority Students
    spasseogfac              Scheme To Provide Assistance To Students Seeking Education Outside Goa In Any Field Of Art And 
  topic scholarship: 0
  topic internship: 0
```
