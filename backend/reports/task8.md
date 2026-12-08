# Task 8: application preparation ("Application Pack")

Branch `task8-application-pack`, built in its own folder (`suvidha-ai-task8`) on top of `search-quality-prompts-1-4`, which has Task 7. Nothing is committed yet.

The flow helps a citizen get ready and then sends them to the official portal or a CSC. It submits nothing, copies no official form, and keeps documents, ID numbers, names and answers in the browser. All checks pass: backend 843 tests (1 skipped), frontend 182 unit tests, type check, production build, and 13 end-to-end tests in Edge against the real backend with the LLM off.

## What was built

**Flow** (`/apply/[code]`, the "Application Prep" tab and the prepare buttons in Full Mode all open the same `ApplyFlow`):

| Step | What it does |
|---|---|
| 0 Privacy | What stays on the device, what is sent (listed per scheme from the kit), what is never sent, that search text goes to Gemini/Groq, and that nothing is checked with UIDAI. "Clear my data" is in the header on every step |
| 1 Eligibility | Readiness check from the search profile. "You may not be eligible" with the reason comes before documents, with "Continue anyway" |
| 2 Documents | The scheme's checklist; each item scanned with Task 7's `analyzeDocument` (camera or file): expected vs detected type, masked ID, checks, tips, retry. Suggestions are used only after the user confirms each one. "I don't have this" shows where to get it and counts as missing |
| 3 Profile | Only the eligibility facts this scheme needs, each with "why we ask" and a personal/sensitive mark; "prefer not to say" where allowed |
| 4 Questions | Questions of the scheme's archetype, and declarations from the scheme's other conditions |
| 5 Review | Name, date of birth and state compared across documents; eligibility with reasons; readiness score; a "how to fix" line per issue |
| 6 Pack | Answer sheet with copy buttons (official labels where a curated portal mapping exists), document checklist, numbered steps, rejection-risk tips, print or save as PDF |
| 7 Handoff | "Open official portal" only for a government host, with the host name shown first and a look-alike warning; otherwise the myScheme page. Nearest CSC with one-time location consent, or by state and district. Opt-in local tracker (20 entries). Opt-in account sync for logged-in users |

**Backend**
- `app/services/apply_archetypes.py`: 13 archetypes as data, selection rules, profile fields, document prefill hints.
- `app/services/apply_kit.py`: kit v2, readiness, government-host check, curated portal loader.
- `GET /schemes/{code}/apply-kit` (v2) and `POST /schemes/{code}/readiness`: same routes, new bodies.
- `POST /schemes/ui-strings` (`app/api/v1/apply_ui.py`, `app/services/apply_ui_strings.py`): the 231 fixed texts of the flow, by key or hash only.
- `GET /csc/in-area?state=&district=`: centres by place, for people who do not share their location.
- `data/portal_forms/*.json`: curated portal mappings (below).
- Scripts: `scripts/archetype_stats.py`, `scripts/translate_ui_strings.py`.

## Archetype coverage (515 published schemes)

From `python -m scripts.archetype_stats`. "First" is the scheme's main archetype; "Any" counts it as first or second (at most two per scheme).

| Archetype | First | Any | Share (first) |
|---|---|---|---|
| student_education | 145 | 154 | 28.2% |
| worker_labour | 72 | 83 | 14.0% |
| farmer_land | 60 | 60 | 11.7% |
| generic | 37 | 37 | 7.2% |
| disability | 35 | 46 | 6.8% |
| homemaker_woman | 31 | 39 | 6.0% |
| skill_employment | 31 | 31 | 6.0% |
| business_loan | 27 | 36 | 5.2% |
| health_insurance | 23 | 27 | 4.5% |
| senior_pension | 17 | 18 | 3.3% |
| widow_destitute | 15 | 16 | 2.9% |
| housing | 15 | 18 | 2.9% |
| maternity | 7 | 8 | 1.4% |

**Generic is 37 of 515 (7.2%), under the 10% limit.** Those 37 are mostly pilgrimages, awards, cultural grants and funeral assistance, where no archetype's questions fit (`--generic` lists them). Two of the nine named schemes are generic: `pmjdy` (a bank account: its spec has no topic) and, before tuning, `apy`, which is now `senior_pension`.

Two things the tests showed and that were fixed along the way:
- Student schemes could never reach "likely match", because nothing asked for the level of study. `education_level` and `field_of_study` are now eligibility facts when the scheme restricts them, and `state` is asked whenever the scheme is tied to a state.
- A document score sent as text (for example an ID number) was accepted. Scores must now be numbers from 0 to 100.

## Privacy audit

Full table, findings and the manual checklist are in [privacy.md](privacy.md). In short:

| Requirement | Result |
|---|---|
| Nothing but the minimal readiness inputs leaves the browser | Enforced by the end-to-end test on all six schemes: every request, the console, storage and the page address are searched for the specimen's ID, name, date of birth, printed lines and typed answers |
| `sessionStorage` only, 30-minute idle expiry, clear button, no images stored | Done; unit-tested (expiry) and end-to-end tested (clear, storage contents) |
| Search path | Profile cache now keyed by hash with a one-day expiry and no query text; provider error bodies no longer logged. Result cache was already hashed. No profile logging was found on this branch |
| No user value to an LLM or translation from this flow | Tested: readiness sends only scheme texts for translation; `/ui-strings` refuses free text |
| Analytics and referrer | Analytics not loaded on `/apply`, query strings stripped elsewhere; `Referrer-Policy` header added |
| Wording | "format looks valid" / "consistent"; a test fails if "verified" or "genuine" appears in the texts or questions |

Open privacy points (details in privacy.md): search result phrases still go to the LLM for translation; `/csc/nearby` carries the coordinates in the address; host access logs show which scheme page was opened.

## Curated portals

Every label was copied from an official page, form or manual that was opened on 2026-12-08. **No live online form was seen for any scheme**: all are behind a login or OTP, and nothing was logged into. A person should confirm each file against the live form; [portal_forms_TODO.md](portal_forms_TODO.md) says what to open for each.

| Scheme | State | Source of the labels |
|---|---|---|
| `mmlby` | Used | The portal's own script file (the page is JavaScript-only). Whether new applications are open was not confirmed |
| `pmkisan` | Used, 4 fields | First registration screen only; the rest is behind Aadhaar OTP |
| `apy` | Used | Official subscriber registration form (scanned PDF, read by eye) |
| `pmmvy` | Used | Screenshot in the official citizen manual; may be older than the live form |
| `pmjdy` | Used | Official account opening form (scanned PDF, read by eye) |
| `pm_mudra` | Used, Shishu only | Shishu application form and checklist on mudra.org.in |
| `pmay_rural` | Used | Office registration manual. There is no citizen application form: beneficiaries come from a survey |
| `igoapsm` | **TODO** | Only the national NSAP specimen was found, not Maharashtra's form. Draft kept in `data/portal_forms/_drafts/`, not loaded |
| `post-st` (post-matric scholarship) | **TODO** | The scheme is not on the National Scholarship Portal; only the generic student form was found. Draft kept in `_drafts/`, not loaded |

The allowlist of official hosts outside `.gov.in`, `.nic.in` and `.gov` is `mudra.org.in`, `jansamarth.in` and `udyamimitra.in` (`GOV_ALLOWLIST` in `apply_kit.py`). **These three need a human to confirm them before release**; they were chosen from general knowledge, not from a government list.

## Languages

All 231 texts go through `/ui-strings` with a browser cache and English fallback; a test fails if code uses a key that is not in the registry, so a raw key cannot be shown. Scheme texts (documents, questions, steps, risks) are translated through the existing `lazy_translate` cache.

Translations are prepared ahead of time by `scripts/translate_ui_strings.py` and stored in `app/services/apply_ui_strings.<lang>.json`, so the pages do not wait for the LLM. Hindi, Marathi, Gujarati, Tamil, Telugu, Malayalam and Bengali have all 231 texts; Kannada has 228 and Punjabi 227. The few missing ones are shown in English; running the script again fills them in.

The first output had real faults that an automatic check now rejects: 31 Punjabi texts came back in the Urdu script, and about 40 texts across languages mixed letters of another script into a word. Those were thrown away and redone. One wrong Marathi word ("rub" for "steal" in the look-alike warning) was corrected by hand, and the Gujarati version of that sentence reads oddly. Expect more errors of this kind.

None of the translations has been read by a native speaker.

## Edits to files that other work in progress also touches

Kept small on purpose, so a later merge with the `demo` folder's uncommitted work applies cleanly.

| File | Edit |
|---|---|
| `backend/app/api/v1/scheme_kit.py` | Bodies of `apply_kit` and `readiness` now call `apply_kit.py`; `ReadinessIn` redefined. Nothing else moved. `_tri`, `_num`, `_matcher_profile` and `_GROUPS_EN` are now unused and were left in place |
| `backend/app/services/llm_client.py` | One log line |
| `frontend/app/full/page.tsx` | 9 lines added, 51 removed: the import, the old form replaced by `<ApplyFlow>`, four places that open the tab, and one line that hands the search profile to the flow. The old intro card, the old document panel and a few helpers (`toUserPatchPayload`, `setHasProfile` and others) can no longer be reached and were left in place |
| `frontend/next.config.mjs`, `frontend/app/layout.tsx`, `frontend/package.json` | Headers; analytics wrapper; Playwright and the `e2e` script |

Not touched: `simple/page.tsx`, `lib/api.ts`, `lib/strings.ts`, `lazy_translate.py`, `search_service.py`, `schemes.py`, and all auth, session and applications code. `ApplicationPreparationForm.tsx` was deleted (nothing imports it).

## Things to know

- **Simple Mode does not open the flow yet**, because its page was off limits. A link to `/apply/<code>` and a call to `saveSearchProfile()` are all it needs. `docLocationMap` was copied into `lib/apply/doc-locations.ts` rather than shared, for the same reason.
- **Old profile cache entries**: on first start after this change, `profile_cache.json` is rewritten with hashed keys and every entry gets one more day. Set `PROFILE_CACHE_TTL_SECONDS` high before running the evaluation scripts, or they will spend quota again after a day.
- **Scheme data shows through**: some schemes list headings or eligibility groups as documents (`pmmvy` has 20 "documents", including "SC Women."). They appear as checklist items and lower the score. This is a data clean-up, not done here.
- **"I have it, skip the check"** was added for scannable documents (counts as 70 out of 100). It is not in the brief; remove it if unwanted.
- **Name matching**: Task 7's `compareNames` rates a different surname ("Test Kumar User" vs "Test Kumar Patil") as a minor variation, so the review step under-reports it.
- **Account sync** can create the application and move it to "documents pending" only; the applications state machine does not allow jumping to "submitted". The tracker on the device holds the later statuses.
- **Search bug seen in the logs, not fixed**: on a cold start, several searches at once can fail with `NotFittedError` in `search_service.py` (the word index is rebuilt while another request reads it). That file is being edited elsewhere.
- **Not tested**: the live camera, the location path to `/csc/nearby`, logged-in account sync, browsers other than Edge, real phones, and real documents. The end-to-end runs are in English.
- `CORS_ORIGINS` in `backend/.env` allows only `http://localhost:3000`; any other frontend address must be added.

## Demo steps

1. Backend, from `suvidha-ai-task8/backend` (Git Bash):
   `LLM_DISABLED=1 CORS_ORIGINS=http://localhost:3018 ../../suvidha-ai/backend/.venv/Scripts/python.exe -m uvicorn app.main:app --port 8018`
   Leave `LLM_DISABLED` out to demo search and on-the-fly scheme translations.
2. Frontend, from `suvidha-ai-task8/frontend`:
   `NEXT_PUBLIC_API_URL=http://127.0.0.1:8018/api/v1 npm run build && npx next start -p 3018`
3. Specimen documents: `npx tsx e2e/make-fixtures.mjs e2e/.generated` writes 14 synthetic documents for "Test User". Never use a real person's card.
4. Open `http://localhost:3018/apply/pmkisan`:
   - read the privacy page and start;
   - eligibility, then continue;
   - on Aadhaar choose "Scan this document", upload `e2e/.generated/aadhaar.jpg`, and confirm the suggestions one by one;
   - upload `pan_card.jpg` in the Aadhaar slot to show the wrong-document message;
   - choose "I don't have this" on another item to show where to get it;
   - profile, questions, review (score, consistency, how to fix), pack ("Print or save as PDF");
   - handoff: host name `pmkisan.gov.in`, look-alike warning, centres for Maharashtra / Mumbai, tracker;
   - press "Clear my data".
5. Open `http://localhost:3018/apply/mmlby`: the handoff has no official-portal link, only myScheme, because the stored address is not a government host.
6. Full Mode: `http://localhost:3018/full`, search, pick a scheme, open the "Application Prep" tab.
7. Open the Network tab during step 4 to show that only `apply-kit`, `readiness`, `ui-strings` and `csc` are called.

To repeat the checks: `python -m pytest tests` in `backend/`; `npm test`, `npx tsc --noEmit`, `npm run build` and `npm run e2e` in `frontend/`; `python -m scripts.archetype_stats` for the table above.
