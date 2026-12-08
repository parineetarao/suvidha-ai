# Task 7: document reading and checks

Documents are read in the browser, with no internet needed for the reading itself. Both upload paths (Full Mode and Simple Mode) use one function, `analyzeDocument(file, expectedType, profile)`. All accuracy targets were met, **on synthetic images only**. Expect lower figures on real photos.

## Defects found and fixed

The state before the work is described in [task7_audit.md](task7_audit.md). The main defects:

| Defect | Now |
|---|---|
| Demo results were shown to every user, saved, scored and sent to the server | Only with `?demo=1`, labelled "DEMO DATA", never saved or sent |
| The OCR engine and language files came from a CDN | Served by the app itself |
| A PAN card was accepted as Aadhaar | "This looks like: PAN Card. Expected: Aadhaar Card." |
| PAN, voter ID, marksheet and others had no checks | One registry of document types, with ids matching the backend |
| Full ID numbers were kept in page state, and names in `localStorage` | Last four characters only; no names stored; the old saved data is deleted |
| The server accepted an unmasked Aadhaar number | Rejected with a 422 |
| The server stored "verified" when no checks were sent | The status is `not_checked`; "verified" is never written |
| Sideways photos and PDFs could not be read | Both work, including password-protected PDFs (the password stays in the browser) |
| The application could show "ready" with a document missing or flagged | "Ready" needs every required document checked and none flagged |

## What is checked, and what cannot be

| Document | Checked in the browser |
|---|---|
| Aadhaar | 12 digits, first digit 2-9, Verhoeff checksum. A masked Aadhaar gets a format check only |
| Passport | Number format; check digit when the machine-readable lines are readable |
| PAN | Format, holder type, surname initial. PAN has no public checksum |
| Voter ID, driving licence, Udyam, UDID, e-Shram, job card, ration card | Number format only |
| Bank passbook, cancelled cheque | IFSC format, account number length, bank name |
| Income, caste, domicile, land and other certificates | Expected words, issuing authority, dates and details. An income certificate over a year old gives a warning, not a failure |
| Passport photo | Photo quality only |

**None of this proves that a document is genuine or belongs to the applicant.** A made-up number can pass a format or checksum test. Confirming authenticity needs the issuer, for example licensed UIDAI services for Aadhaar or Protean (formerly NSDL) for PAN. The app therefore says "format looks valid" or "checksum valid", never "verified".

## Measured accuracy

720 generated images: 36 for each of 20 document types, half clean and half damaged (blur, glare, shadow, noise, low resolution, skew, cropping, rotation, mixed). The rules were tuned on seed 7. These figures are from seed 20261, which was not used for tuning.

| Measure | Target | Clean | Damaged |
|---|---|---|---|
| ID number read correctly | 90% / 70% | 99% | 96% |
| Wrong document detected | 90% | 100% | 99% |
| Other fields read correctly | none set | 100% | 95% |
| Correct document flagged as wrong | none set | 0% overall | 0% overall |

ID number by type:

| Type | Clean | Damaged | Misread number accepted |
|---|---|---|---|
| Aadhaar | 100% | 94% | 0 |
| PAN | 94% | 94% | 2 |
| Voter ID | 100% | 100% | 0 |
| Driving licence | 100% | 100% | 0 |
| Passport | 100% | 94% | 1 |
| Bank passbook | 100% | 94% | 0 |
| Ration card | 100% | 100% | 0 |
| Disability / UDID | 100% | 89% | 0 |
| e-Shram | 94% | 100% | 1 |
| Job card | 100% | 94% | 1 |
| Udyam | 100% | 100% | 0 |

With 18 images per cell, one miss moves a figure by about 6 points, so small differences between types mean little.

**Weak spots**
- **Glare** is the worst damage: 86% of ID numbers and 87% of fields. The app warned about glare on 38 of 40 such images.
- **Blur** lowers field reading to 82%.
- **Misread numbers can pass.** In 5 of 396 images a wrong character still gave a well-formed number. Without a checksum this cannot be detected, so users should compare the last four characters.

**Why real results will be lower.** The test cards and the detection rules were written by the same author, so layouts and wording match better than real documents will. Creases, lamination, stamps, handwriting and state-specific layouts are not covered. A trial with consenting volunteers, on their own devices, is the next step before quoting accuracy publicly.

## Other checks run

- Frontend: 113 unit tests, type check and `npm run build` pass. Backend: 554 passed, 1 skipped.
- Production build in Edge with every non-localhost request blocked: the app attempted none. A check took about 2 to 4 seconds on the development laptop. Phones were not tested and will be slower.
- Full Mode: normal, EXIF-rotated and sideways photos, a PAN in place of Aadhaar, a PDF, a locked PDF (wrong, then right password) and a damaged file. Simple Mode: the wrong and the right document, in Tamil. The account and save endpoints were mocked in this run; the real save endpoint is covered by the backend tests.
- Not tested: the live camera, and browsers other than Edge.

## Open points

1. **`ApplyFlow.tsx`, `scanDocument` and `/schemes/ui-strings` are not in the repository**, on any branch. If a teammate has them unpushed, that upload path must be switched to `analyzeDocument` when it arrives.
2. **Translations need review by native speakers.** "How to fix" texts, document names and main results exist in all 10 languages. Other texts are in English, Hindi and Marathi and fall back to English, because the ui-strings endpoint is missing. Simple Mode's document hints still fall back to Hindi.
3. **Older database rows may still say "verified".** No migration was made.
4. **Older clients get a 422** from `POST /documents/verify` if they send the previous check names.
5. **Prefilling is for Task 8.** `mapFieldsToProfile(results)` is ready and tested but not connected to the form.

## Demo steps

1. Start the backend as usual. In `frontend/`, run `npm install`, `npm run build` and `npm start`. The build copies the OCR files (about 23 MB) into `public/`; they are not committed.
2. Open `http://localhost:3000/full`, fill in the profile and go to the document check. Use a specimen, not a real person's card.
3. Upload an Aadhaar specimen: masked number, "Checksum valid" and editable fields.
4. Upload a PAN specimen in the Aadhaar slot: the wrong-document message.
5. Turn the Wi-Fi off and check again: reading still works with everything running on the laptop.
6. With no specimen at hand, open `http://localhost:3000/full?demo=1` and pick a sample. The "DEMO DATA" label stays visible.

To repeat the measurements, in `frontend/`: `npm test`, and `npm run ocr:selftest -- --count 36 --seed 20261`.
