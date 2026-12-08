import type { Lang } from '@/lib/strings'

/** All 10 UI languages. Text without a translation falls back to English (see translations.ts). */
export type DocLang = Lang

/**
 * Every document type id, in one place. The backend keeps the same list in
 * backend/app/services/document_types.py; tests on both sides fail if they drift apart.
 */
export const DOCUMENT_TYPES = [
  'aadhaar',
  'pan_card',
  'voter_id',
  'driving_licence',
  'passport',
  'bank_passbook',
  'income_certificate',
  'caste_certificate',
  'domicile_certificate',
  'ration_card',
  'land_record',
  'disability_certificate',
  'birth_certificate',
  'death_certificate',
  'marriage_certificate',
  'marksheet',
  'bonafide_letter',
  'eshram_card',
  'job_card',
  'udyam_registration',
  'passport_photo',
  // Requirements that several documents satisfy, or that are not a document at all.
  'age_proof',
  'education_certificate',
  'mobile_linked',
  'other',
] as const

export type DocumentType = (typeof DOCUMENT_TYPES)[number]

export type ReadinessStatus = 'not_uploaded' | 'processing' | 'ready' | 'warning' | 'unclear' | 'error'

export type Confidence = 'high' | 'medium' | 'low'

/**
 * valid       a checksum passed (Aadhaar Verhoeff, passport MRZ)
 * format_only the format is right, and nothing stronger can be checked on the device
 * invalid     something was read, but it breaks a rule
 * unreadable  nothing usable was read
 * None of these says a document is genuine.
 */
export type ValidationLevel = 'valid' | 'format_only' | 'invalid' | 'unreadable'

/** An ID number as it may leave the validators: never more than its last four characters. */
export interface MaskedId {
  last4: string
  /** True when no rule failed, i.e. level is "valid" or "format_only". */
  valid: boolean
  level: ValidationLevel
}

export type IdKey =
  | 'aadhaar'
  | 'pan'
  | 'voter_id'
  | 'driving_licence'
  | 'passport'
  | 'account'
  | 'udid'
  | 'eshram'
  | 'job_card'
  | 'udyam'
  | 'ration_card'

export interface ValidatorResult {
  level: ValidationLevel
  extracted: Partial<Record<IdKey, MaskedId>>
  /** Issue keys, see DR.issues in translations.ts. */
  reasons: IssueKey[]
}

export type FieldKey =
  | 'full_name'
  | 'date_of_birth'
  | 'gender'
  | 'state'
  | 'pincode'
  | 'father_or_spouse_name'
  | 'account_holder_name'
  | 'ifsc'
  | 'bank_name'
  | 'branch'
  | 'survey_number'
  | 'land_area'
  | 'land_owner_name'
  | 'category'
  | 'issuing_authority'
  | 'issue_date'
  | 'expiry_date'
  | 'annual_income'
  | 'disability_percentage'

/** A suggestion read from a document. The user can correct it before it is used anywhere. */
export interface ExtractedField {
  value: string
  /** 0-1 */
  confidence: number
  source: DocumentType
}

export type DocumentFields = Partial<Record<FieldKey, ExtractedField>>

export type IssueKey =
  | 'docTypeMismatch'
  | 'typeUnconfirmed'
  | 'textTooShort'
  | 'nameUnreadable'
  | 'nameMismatch'
  | 'aadhaarNumberNotFound'
  | 'aadhaarNumberUnclear'
  | 'aadhaarVidOnly'
  | 'dobNotFound'
  | 'idNotFound'
  | 'idInvalid'
  | 'panSurnameMismatch'
  | 'accountNumberNotFound'
  | 'ifscNotFound'
  | 'incomeAmountNotFound'
  | 'issuingAuthorityNotFound'
  | 'certificateOutdated'
  | 'documentExpired'
  | 'familyInfoNotFound'
  | 'landIdentifierNotFound'
  | 'ownerNameInitials'
  | 'dateOrRefNotFound'
  | 'disabilityPercentNotFound'
  | 'casteCategoryNotFound'
  | 'photoNotSuitable'

export interface DocumentIssue {
  code: IssueKey
  severity: 'warning' | 'critical'
}

export type CheckKey = 'readable' | 'type' | 'format' | 'checksum' | 'name' | 'date'

export interface DocumentCheck {
  key: CheckKey
  passed: boolean
}

export type TypeMatch = 'match' | 'mismatch' | 'unknown'

export type ReadinessBand = 'ready' | 'review' | 'fix'

export interface DocumentReadinessResult {
  /** The type the user was asked for. */
  documentType: DocumentType
  /** The type the text looks like, when that is clear enough to say. */
  detectedType?: DocumentType
  typeMatch: TypeMatch
  status: ReadinessStatus
  confidence: Confidence
  level: ValidationLevel
  ocrConfidence?: number
  /** OCR text with every ID-like number masked. Held in memory only. */
  extractedText: string
  fields: DocumentFields
  ids: Partial<Record<IdKey, MaskedId>>
  checks: DocumentCheck[]
  issues: DocumentIssue[]
  quality: ImageQualityCode[]
  /** 0-100, see readiness-score.ts for the weights. */
  score: number
  band: ReadinessBand
  completedAt?: string
  /** Name as read from the document (may be user-corrected). */
  extractedName?: string
  /** True once the user has manually corrected the extracted name. */
  nameManuallyCorrected?: boolean
  /** True when this result came from a demonstration sample, never real OCR. */
  isDemo?: boolean
}

export type NameMatchLabel = 'match' | 'minor_variation' | 'mismatch' | 'insufficient'

export interface NameComparison {
  documentType: DocumentType
  extractedName: string
  label: NameMatchLabel
  similarity: number
}

export type ImageQualityCode = 'too_small' | 'too_dark' | 'too_bright' | 'low_contrast' | 'possibly_blurry' | 'glare'

export interface OCRStageUpdate {
  stageKey:
    | 'preparing_image'
    | 'loading_language_model'
    | 'reading_document'
    | 'extracting_fields'
    | 'checking_issues'
    | 'preparing_result'
  progress: number // 0-100
}

export type ReasonKey =
  | 'identityProof'
  | 'directBenefitTransfer'
  | 'incomeProof'
  | 'householdProof'
  | 'landOwnershipProof'
  | 'categoryProof'
  | 'residenceProof'
  | 'photoRequirement'
  | 'ageProof'
  | 'disabilityProof'
  | 'familyProof'
  | 'educationProof'
  | 'workProof'
  | 'contactProof'
  | 'otherRequirement'

export interface RequiredDocumentRef {
  type: DocumentType
  required: boolean
  /** Key in DR.reasons. */
  reasonKey: ReasonKey
}

/** What may be kept in localStorage: masked identifiers, codes and scores. No names, no text. */
export interface StoredDocumentReadiness {
  documentType: DocumentType
  status: ReadinessStatus
  confidence: Confidence
  level: ValidationLevel
  issueCodes: IssueKey[]
  maskedIds: Partial<Record<IdKey, string>>
  score: number
  completedAt?: string
  readinessScore?: number
}
