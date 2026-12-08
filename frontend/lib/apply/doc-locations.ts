/**
 * Where a missing document can be obtained. The places are the ones Simple mode shows
 * (docLocationMap in app/simple/page.tsx); the English text is in ui-strings.en.json under
 * "where.<id>", so it is translated like every other text of the flow.
 */
import type { DocumentType } from '@/lib/document-readiness/types'
import type { UiKey } from './ui-strings'

export const DOC_LOCATIONS = {
  aadhaar: 'where.aadhaar',
  passbook: 'where.passbook',
  khasra: 'where.khasra',
  ration: 'where.ration',
  income: 'where.income',
  mobile: 'where.mobile',
  photo: 'where.photo',
  marksheet: 'where.marksheet',
  bonafide: 'where.bonafide',
  pan: 'where.pan',
  age: 'where.age',
  marriage: 'where.marriage',
  business_reg: 'where.business_reg',
  default: 'where.default',
} as const satisfies Record<string, UiKey>

export type DocLocationId = keyof typeof DOC_LOCATIONS

const BY_TYPE: Partial<Record<DocumentType, DocLocationId>> = {
  aadhaar: 'aadhaar',
  bank_passbook: 'passbook',
  land_record: 'khasra',
  ration_card: 'ration',
  income_certificate: 'income',
  caste_certificate: 'income',
  domicile_certificate: 'income',
  mobile_linked: 'mobile',
  passport_photo: 'photo',
  marksheet: 'marksheet',
  education_certificate: 'marksheet',
  bonafide_letter: 'bonafide',
  pan_card: 'pan',
  age_proof: 'age',
  birth_certificate: 'age',
  death_certificate: 'age',
  marriage_certificate: 'marriage',
  udyam_registration: 'business_reg',
}

/** The text key for the place to get a document of this type. */
export function docLocationKey(type: DocumentType): UiKey {
  return DOC_LOCATIONS[BY_TYPE[type] ?? 'default']
}
