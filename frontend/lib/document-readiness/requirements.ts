import { classifyLabel } from './document-registry'
import type { DocumentType, ReasonKey, RequiredDocumentRef } from './types'

const REASONS: Record<DocumentType, ReasonKey> = {
  aadhaar: 'identityProof',
  pan_card: 'identityProof',
  voter_id: 'identityProof',
  driving_licence: 'identityProof',
  passport: 'identityProof',
  bank_passbook: 'directBenefitTransfer',
  income_certificate: 'incomeProof',
  caste_certificate: 'categoryProof',
  domicile_certificate: 'residenceProof',
  ration_card: 'householdProof',
  land_record: 'landOwnershipProof',
  disability_certificate: 'disabilityProof',
  birth_certificate: 'ageProof',
  death_certificate: 'familyProof',
  marriage_certificate: 'familyProof',
  marksheet: 'educationProof',
  bonafide_letter: 'educationProof',
  eshram_card: 'workProof',
  job_card: 'workProof',
  udyam_registration: 'workProof',
  passport_photo: 'photoRequirement',
  age_proof: 'ageProof',
  education_certificate: 'educationProof',
  mobile_linked: 'contactProof',
  other: 'otherRequirement',
}

/** Maps a scheme's free-text document list to known types, one entry per type. */
export function documentsRequiredToRefs(documents: string[]): RequiredDocumentRef[] {
  const types = new Set(documents.map((d) => classifyLabel(d.replace(/_/g, ' '))))
  return [...types].map((type) => ({ type, required: true, reasonKey: REASONS[type] }))
}

/** A linked mobile number is a requirement, but there is nothing to photograph. */
export function hasDocumentToCheck(type: DocumentType): boolean {
  return type !== 'mobile_linked'
}
