"""
Document type ids. The same list is in frontend/lib/document-readiness/types.ts (DOCUMENT_TYPES);
tests/test_documents.py fails if the two differ.
"""

DOCUMENT_TYPES = (
    "aadhaar",
    "pan_card",
    "voter_id",
    "driving_licence",
    "passport",
    "bank_passbook",
    "income_certificate",
    "caste_certificate",
    "domicile_certificate",
    "ration_card",
    "land_record",
    "disability_certificate",
    "birth_certificate",
    "death_certificate",
    "marriage_certificate",
    "marksheet",
    "bonafide_letter",
    "eshram_card",
    "job_card",
    "udyam_registration",
    "passport_photo",
    # Requirements that several documents satisfy, or that are not a document at all.
    "age_proof",
    "education_certificate",
    "mobile_linked",
    "other",
)
