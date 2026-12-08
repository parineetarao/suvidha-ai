# Task 10: Simple Mode results

## What was found (before any change)

- Simple Mode called `POST /schemes/voice-search` (the only caller was `sendMessage` in `frontend/app/simple/page.tsx`).
  Voice input is transcribed to text first, so there was no separate voice path.
- `voice-search` already ran `smart-search` inside, then kept only the `llm_eligibility` reason, so the page never saw
  `status`, `tier` or `missing_information`.
- Results were a horizontal card carousel with a `NN%` pill, `+weight` per reason, and the old strict-matcher claim
  "meets every listed criterion". Missing details appeared as raw keys ("annual_income").
- The document checklist was already taken from the top result's own `documents_required` (the patch note was out of date).

## What changed

| Area | Change |
|---|---|
| Endpoint | `POST /schemes/smart-search` (limit 50, query up to 500 characters) plus `POST /schemes/understand` on the same text. `voice-search` is no longer used by Simple Mode. |
| List | `frontend/components/simple/scheme-results.tsx`: vertical list, `PAGE_FIRST=5`, `PAGE_NEXT=10`, "Showing N of M", `aria-live` announcement, focus and scroll to the first new item, paging resets on a new search or language change. Order: tier, then confidence (the API order is kept for ties). |
| Card | Category icon, name (selected language), one-line benefit, status chip (green check "Likely for you" / amber warning "Check eligibility"), "We need ..." chips, Listen / Details / Prepare. Details opens in place. No numbers. |
| Headings | "Made for you" (tier `built_for_you`) and "May also apply", only when the API sends a tier. |
| Reason | The one sentence the API builds from matched and missing phrases. The "meets every listed criterion" text is gone from Simple Mode. |
| Names and greetings | `/understand` returning `needs_details` shows its (translated) message instead of results. |
| Language change | The latest results are searched again in the new language. |
| Strings | `components/simple/scheme-strings.ts`, all 10 languages, English fallback. |
| Phones | The 220px sidebar is hidden below 768px (it took half of a phone screen). Its buttons are repeated in the bottom bar. |
| WhatsApp share | The "% match" text is removed. |

## Not done, on purpose

- "We need ..." chips ask for the detail in chat and put the cursor in the text box. The Task 11 question flow does not exist yet, so nothing more happens.
- The chip text is the API's `missing_information` string split on commas. It carries no keys. Task 11 may want keys from `/schemes/refine`.
- The 9 new strings per language were written by me, not reviewed by a native speaker.
- The old, unused voice-search code (`lib/scheme-voice-search.ts`, `STRICT_MATCH_VOCAB`, the hard-coded `schemeData` carousel) was left in place.

## Tests

- `npm test`: 149 passed (9 new in `tests/simple/scheme-results.test.tsx`: 5, +10, +10, end state, reset on new results and on language change, aria-live, scroll target, chips, headings, no numbers).
- `npm run e2e` (Playwright, Pixel 7, production build, API mocked): 3 passed. 48 mocked results page 5, 15, 25, 35, 45, 48 in API order; every button in the list is at least 48px tall with 16px text; no `%` or `+NN` on the page; Details, "We need" chip, and needs_details.
- One unmocked run against the real Docker backend (`E2E_BASE_URL=http://localhost:3000`): "Showing 5 of 8", first card "Mahila Kisan Yojana (Maharashtra)", Check eligibility, "We need annual income".
- `npm run build`: passes.

## Screenshots

| Before | After |
|---|---|
| `task10/before-carousel.png` (mocked old `voice-search`, 10 results) | `task10/after-first-5.png`, `task10/after-all-48.png`, `task10/after-details-open.png`, `task10/after-live-backend.png` |
