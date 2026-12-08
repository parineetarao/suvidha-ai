# Task 7 audit: document OCR before any change

Audited at commit `82bc45b` (branch `search-quality-prompts-1-4`). Nothing was changed before this was written.

## 0. Where the newest OCR work lives

| Branch | Commits touching the OCR code that this branch lacks |
|---|---|
| `origin/feature/aadhaar-ocr-fixes` (tip `333c558`) | 0, already merged |
| `origin/main` (tip `209d9c0`) | 0, already merged |
| every other remote branch | 0 |

`333c558` holds the latest OCR work (Verhoeff check, VID exclusion, OCR digit look-alikes, the English-only second pass). It is an ancestor of this branch, so there was nothing to merge or cherry-pick. `origin/member2/scheme-service` has one commit this branch lacks (`3696e6e`), which does not touch OCR files.

**Files named in the brief that do not exist.** `components/full-mode/ApplyFlow.tsx`, its `scanDocument`, and the `/schemes/ui-strings` endpoint are not on any local or remote branch, in any dangling commit, or anywhere else in the project folder. If they exist on a teammate's machine, they have not been pushed.

## 1. Demo helpers: fake results did reach the real flow

- `DocumentReadinessCheck` had `demoEnabled = true` by default, and neither page turned it off. Every user saw the demo buttons.
- `DemoScenarioPicker` listed all five scenarios whatever document was open. Choosing "Bank Passbook" while checking Aadhaar stored a passbook result in the Aadhaar slot.
- In Full Mode a demo result went through the same `handleDocResult` as a real one. It was written to `localStorage`, counted in the readiness score, and **sent to `POST /documents/verify`**.
- The "Aadhaar - Ready" sample number fails the Verhoeff check, so it did not even show as ready.

## 2. Duplicate logic

- `ApplyFlow.scanDocument` is not in the repository (see above). Both real upload paths (Full Mode and Simple Mode) use `DocumentReadinessCheck`.
- The readiness score was written twice: `readiness-score.ts`, and an inline copy in `app/simple/page.tsx`.
- Document labels were mapped to types in three places: `_DOC_TYPES` (backend), `documentsRequiredToRefs` (Full Mode) and `mapSimpleDocIdToType` (Simple Mode). The two frontend ones turned PAN, voter ID, marriage certificate and marksheet into `other`, which has no checks.

## 3. Tesseract loads from a CDN

`ocr.ts` set no paths, so tesseract.js 7 used its defaults, all on `cdn.jsdelivr.net`: `worker.min.js`, the wasm core, and `{eng,hin,mar}.traineddata.gz`. With no internet the first check fails. Afterwards the language data is cached in IndexedDB, while the worker and core depend on the browser HTTP cache.

## 4. Devanagari keywords

Checked by code point in node: all 30 non-ASCII keywords in `document-config.ts` are inside U+0900-U+097F, NFC-normalised, with no BOM. The mojibake was terminal display only.

## 5. Image handling

| Aspect | Before |
|---|---|
| EXIF orientation | Honoured for OCR through `createImageBitmap` |
| Size | Long side brought to 1800-2600 px, upscaling capped at 3x |
| Cleaning | Grayscale and 1-99% contrast stretch; no adaptive threshold |
| Rotation | None: a sideways or upside-down photo was read as noise |
| Quality | Size, brightness, contrast, blur. No glare check. Warnings disappeared as soon as a result was shown |
| PDF | Rejected |

## 6. Other defects found

1. **Wrong-document detection rarely fired.** It needed zero keyword hits for the expected type. A PAN card shares "Government of India" with Aadhaar, so it was accepted as Aadhaar.
2. **The full ID number was displayed and kept.** `extractedText` held the raw OCR text, with the full Aadhaar or account number, in page state and in the "What was read" panel.
3. **Names were written to `localStorage`**, although only masked identifiers, booleans and scores are allowed there.
4. **The server accepted a full ID.** `masked_id` was any string up to 20 characters, so an unmasked 12-digit Aadhaar passed.
5. **Empty checks meant "verified".** `all({}.values())` is true, so `POST /documents/verify` with no checks stored `verified`.
6. **Misleading wording.** Full Mode said "Verification saved to server".
7. **Wrong message.** `aadhaar_number_unclear` had no entry in the result card's lookup table, so users saw "Something went wrong".
8. **Income certificate age** compared years only: one issued in January 2025 was still "current" in December 2026.
9. **Name guessing.** With no label match, the first alphabetic line (often a heading) became the person's name and could raise a false name mismatch. "Name" also matched "Father's Name".
10. **Account number** was the longest 9-18 digit run on the page, so a mobile, CIF or MICR number could win.
11. **Passport photos** always ended as "unclear", because a photo has no text.
12. Devanagari and English spellings of the same name compared as a mismatch.
13. Users of the other seven languages saw Hindi, not their language or English.
