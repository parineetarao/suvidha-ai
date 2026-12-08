# Privacy: what the app holds, where, for how long, and who receives it

Written for Task 8 (application preparation), 2026-12-08. It covers the preparation flow and the search path that leads into it. It does not cover accounts, login or the saved-applications list (Member 1's and the applications code, which Task 8 did not change).

The rule for the preparation flow: **documents, what is read from them, ID numbers, names and form answers never leave the browser.** The server receives the scheme code, the language and the few eligibility facts that scheme's rules compare. We do not check anything with UIDAI or any government system, and the pages say "format looks valid" or "consistent", never "verified" or "genuine".

## 1. Preparation flow (`/apply/[code]`, and the "Application Prep" tab in Full Mode)

| Data item | Where it lives | How long | Who receives it |
|---|---|---|---|
| Photo or PDF of a document | Browser memory only, while it is being read | Until the check ends or the step is left; preview addresses are revoked | Nobody. Never stored, never sent |
| Text read from a document (OCR) | Browser memory only | Dropped after the fields are picked out | Nobody |
| Full ID numbers (Aadhaar, PAN, account number and others) | Not kept. Only the last 4 characters survive the check | n/a | Nobody |
| Masked ID (last 4), document type, checks passed or failed, score | `sessionStorage` (`suvidha.apply.scheme.<code>`) | 30 minutes idle, tab close, or "Clear my data" | The score (0 to 100) per document goes to `POST /readiness`. Nothing else |
| Name, date of birth and state read from each document (for the consistency check) | `sessionStorage` | Same | Nobody |
| Details the user confirmed from a scan (name, father's or spouse's name, pincode, bank name, IFSC, branch and others) | `sessionStorage` (`suvidha.apply.common`) | Same | Nobody. They appear on the answer sheet on the device |
| Eligibility facts: state, age, gender, family income, social category, widow, BPL, disability percentage, kind of work, level and field of study | `sessionStorage` (`suvidha.apply.common`) | Same | **Our server**, in `POST /schemes/{code}/readiness`, and only the ones this scheme needs. Not stored, not logged, not sent on to any LLM or translation |
| Facts understood from the search (handed to the flow) | `sessionStorage` (`suvidha.apply.search-profile`) | Same | As the row above |
| Answers to the scheme questions (land area, marks, loan amount and so on) | `sessionStorage` | Same | Nobody. The server is told only *which* questions have an answer |
| Declarations ticked | `sessionStorage` | Same | Which ones are ticked (true/false) go to `/readiness` |
| Answer sheet and application pack | Built on the device when the page is shown; printed or saved as PDF by the browser | Not stored by us | Nobody, unless the user shares the printout |
| Location, for "nearest centre" | Read once after the user agrees; not put in any storage | Dropped after the request | **Our server**, in `GET /csc/nearby` (latitude and longitude). Not stored or logged by our code |
| State and district picked for the centre list | Browser memory | Until the step is left | **Our server**, in `GET /csc/in-area` |
| Application tracker (opt-in): scheme code, scheme name, date, status, reference number the user typed | `localStorage` (`suvidha.apply.tracker`), at most 20 entries | Until the user deletes an entry or all of them | Nobody |
| Account sync (opt-in, logged-in users only): scheme id and status | Server database, through the existing applications API | As that API already keeps it | **Our server** |
| Texts of the pages in the chosen language | `localStorage` (`suvidha.apply.ui.<lang>`); not personal | Until the texts change | The server is told the language only |
| Scheme code and language | Page address (`/apply/pmkisan`) and request | n/a | **Our server** |

What the address bar, the console and analytics get: nothing personal. The address never gains a query string or hash, the flow writes nothing to the console, page analytics are switched off on `/apply`, and those pages send no referrer.

## 2. Search path (Simple Mode and Full Mode search, voice)

| Data item | Where it lives | How long | Who receives it |
|---|---|---|---|
| The words typed or spoken into search | Server memory during the request | The request | **Google Gemini or Groq** (whichever is configured), to read the profile out of the sentence, unless `LLM_DISABLED=1`. The preparation flow's privacy notice says so |
| The profile the LLM read from a query | `backend/profile_cache.json`, keyed by a hash of the query. The query text is not in the file | One day (`PROFILE_CACHE_TTL_SECONDS`) | Stays on our server |
| Search results | Redis, keyed by a hash of the request | 10 minutes | Stays on our server |
| Short result phrases (for example "state (Maharashtra)") in another language | Server memory | Until restart | **Gemini or Groq**, for translation. These phrases can carry a fact from the search (state, age band, category) |
| Voice recording | Server memory | The request; never written to disk | Our server's own speech model. In Chrome and Edge the browser's speech service is used first, which is Google's or Microsoft's |
| Server logs | Log output | As the host keeps logs | Counts, scheme codes, timings and status codes. No query text, no profile, no request bodies, no LLM error bodies |

## 3. What the audit found and what changed

| Finding | Now |
|---|---|
| `profile_cache.json` used the query text as its key and never expired | Key is a SHA-256 hash; entries expire after one day; old entries are re-keyed on first load so the text is removed from the file. The file is ignored by git and was never committed |
| `app/core/cache.py` (search results in Redis) | Already keyed by a hash, with a 10-minute life. No change needed; a test now checks it |
| LLM provider error bodies were logged (first 200 characters; a provider can quote the prompt) | Only the provider name and status code are logged |
| The reranker logged the LLM's reason for each scheme, which describes the person | Logs the scheme code and status only. This module is not on the live search path today |
| Smart search logging the extracted profile at INFO | Not present on this branch: the search logs counts only. Nothing to change |
| `POST /readiness` accepted any profile keys and the form answers | Accepts only the scheme's `needs`, with closed values; any other key or a free-text value is a 422 that echoes neither |
| No `/ui-strings` endpoint existed | Added so that it serves only the app's own texts (by key or hash), with size and rate limits. Free text is refused before any translation |
| `@vercel/analytics` ran on every page with full addresses | Not loaded on `/apply`; elsewhere the query string and hash are removed before an event is sent |
| No `Referrer-Policy` | `no-referrer` on `/apply`, `strict-origin-when-cross-origin` elsewhere |
| `LLM_DISABLED` | Honoured in one place (`llm_client`); with it set, search uses rules and nothing is sent or cached. Tested |

Still open:
- **Search phrases go to the LLM for translation** (section 2, row 4). They hold facts, not names or numbers, but it is more than the search text itself. Preparing these phrases ahead of time would end it.
- **The browser's own speech recognition** sends audio to the browser vendor. This is how the browser feature works; `NEXT_PUBLIC_VOICE_INPUT=server` avoids it.
- **Host-level logs** (Vercel, Caddy, uvicorn access log) record IP address, time and path, including `/apply/<scheme code>`. A reader of those logs can tell which scheme a visitor looked at.
- **`/csc/nearby` puts latitude and longitude in the request address**, so an access log would record them. Moving it to a POST body, or rounding the coordinates in the browser, would fix this; the CSC route was left as it is.
- **Older rows and browsers**: data saved by earlier versions in `localStorage` is removed by Task 7's cleanup; nothing new was checked here.

## 4. Tests that enforce this

| Requirement | Test |
|---|---|
| No image, OCR text, ID number, name, date of birth or answer in any request; only localhost; only the four expected endpoints; readiness body has only its five keys | `frontend/e2e/apply.spec.ts` (every full run, six schemes) |
| `sessionStorage` empty before consent and after "Clear my data"; no full ID in storage; address never gains a query or hash; nothing personal in the console | same |
| 30-minute idle expiry, clear, masking, tracker limit of 20, analytics filter | `frontend/tests/apply/*.test.ts` |
| `/readiness` refuses extra keys and free text, logs nothing from the body, and sends no user value to a translation | `backend/tests/test_apply_kit.py` |
| `/ui-strings` refuses anything that is not the app's own text; rate limit | `backend/tests/test_apply_ui_strings.py` |
| Profile cache holds no query text, expires, re-keys old entries; provider error bodies are not logged; cache file not in git | `backend/tests/test_search_privacy.py` |
| Official-portal link only for a government host | `backend/tests/test_apply_archetypes.py`, `test_apply_kit.py`, and the e2e link test |

## 5. Manual checklist (before a demo or release)

1. Open `/apply/pmkisan` with the browser's Network tab open and run the whole flow with a **specimen** document. Check that the only requests to the API are `apply-kit`, `readiness`, `ui-strings` and, if used, `csc/...`, and that the `readiness` body holds no name or number from the document.
2. In the Application tab, look at Session Storage: no image data, no full ID number. Local Storage: only `suvidha.apply.ui.*` and, if you opted in, `suvidha.apply.tracker`.
3. Press "Clear my data": Session Storage is empty and the flow is back at the privacy notice.
4. Leave the tab idle for 31 minutes and come back: the flow has restarted.
5. Close the tab and reopen the address: nothing is remembered (except the tracker, if you opted in).
6. Check the response headers of `/apply/pmkisan`: `Referrer-Policy: no-referrer`. Check that no request goes to a Vercel analytics address on that page.
7. On the handoff step, check that the host name shown is the real government site, and that a scheme without a government address (for example `mmlby` today) offers only the myScheme link.
8. Read the server log of the run: no query text, no profile values, no request bodies.
9. Confirm `backend/profile_cache.json` holds only hashed keys (`v3|` followed by 64 hex characters).
10. Read the privacy notice in each language you will demo and confirm it still says what is sent, what is not, and that search text goes to the LLM providers.
