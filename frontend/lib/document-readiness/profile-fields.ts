import type { ProfileData } from '@/app/full/page'
import { parseDate } from './text-utils'
import type { DocumentReadinessResult, DocumentType, ExtractedField, FieldKey } from './types'

/** Profile keys a document can suggest: form fields, plus details the form does not have yet. */
export type ProfileFieldKey =
  | Extract<keyof ProfileData, 'fullName' | 'age' | 'gender' | 'state' | 'income' | 'bankName' | 'ifscCode' | 'surveyNumber' | 'landArea'>
  | 'dateOfBirth'
  | 'pincode'
  | 'fatherOrSpouseName'
  | 'accountHolderName'
  | 'bankBranch'
  | 'landOwnerName'
  | 'category'
  | 'disabilityPercentage'

export type ProfileSuggestions = Partial<Record<ProfileFieldKey, ExtractedField>>

const DIRECT: Partial<Record<FieldKey, ProfileFieldKey>> = {
  full_name: 'fullName',
  date_of_birth: 'dateOfBirth',
  gender: 'gender',
  state: 'state',
  pincode: 'pincode',
  father_or_spouse_name: 'fatherOrSpouseName',
  account_holder_name: 'accountHolderName',
  ifsc: 'ifscCode',
  bank_name: 'bankName',
  branch: 'bankBranch',
  survey_number: 'surveyNumber',
  land_area: 'landArea',
  land_owner_name: 'landOwnerName',
  category: 'category',
  annual_income: 'income',
  disability_percentage: 'disabilityPercentage',
}

/**
 * Who to believe when two documents disagree. Identity documents beat certificates, which beat the
 * rest, whatever the OCR confidence. Confidence decides within a group.
 */
const IDENTITY: DocumentType[] = ['aadhaar', 'passport', 'voter_id', 'driving_licence', 'pan_card']
const CERTIFICATES: DocumentType[] = ['birth_certificate', 'domicile_certificate', 'caste_certificate', 'income_certificate', 'disability_certificate']
const rank = (source: DocumentType) => (IDENTITY.includes(source) ? 2 : CERTIFICATES.includes(source) ? 1 : 0)

const ACRES: Record<string, number> = { hectare: 2.47105, acre: 1, guntha: 0.025 }

function toAcres(area: string): string | undefined {
  const [amount, unit] = area.trim().split(/\s+/)
  const acres = Number(amount) * (ACRES[unit] ?? NaN)
  return acres > 0 ? String(Math.round(acres * 100) / 100) : undefined
}

/** Whole years. With only a birth year, the age may be one too high, so confidence is reduced. */
function toAge(dob: ExtractedField, today: Date): ExtractedField | undefined {
  const yearOnly = /^\d{4}$/.test(dob.value)
  const born = yearOnly ? new Date(+dob.value, 0, 1) : parseDate(dob.value)
  if (!born) return undefined
  const hadBirthday =
    today.getMonth() > born.getMonth() || (today.getMonth() === born.getMonth() && today.getDate() >= born.getDate())
  const age = today.getFullYear() - born.getFullYear() - (hadBirthday ? 0 : 1)
  if (age < 0 || age > 120) return undefined
  return { ...dob, value: String(age), confidence: yearOnly ? Math.round(dob.confidence * 70) / 100 : dob.confidence }
}

/**
 * Turns checked documents into suggestions for the profile form. Pure. Demo results and wrong
 * documents are ignored, names stay exactly as printed, and ID numbers are never included.
 */
export function mapFieldsToProfile(results: DocumentReadinessResult[], today = new Date()): ProfileSuggestions {
  const out: ProfileSuggestions = {}
  for (const result of results) {
    if (result.isDemo || result.typeMatch === 'mismatch') continue
    for (const [key, field] of Object.entries(result.fields) as [FieldKey, ExtractedField][]) {
      const target = DIRECT[key]
      const value = key === 'land_area' ? toAcres(field.value) : field.value.trim()
      if (!target || !value) continue
      const current = out[target]
      const better =
        !current || rank(field.source) > rank(current.source) || (rank(field.source) === rank(current.source) && field.confidence > current.confidence)
      if (better) out[target] = { ...field, value }
    }
  }
  // A name from a passbook or land record is better than none.
  const fallback = out.accountHolderName ?? out.landOwnerName
  if (!out.fullName && fallback) out.fullName = fallback
  const age = out.dateOfBirth && toAge(out.dateOfBirth, today)
  if (age) out.age = age
  return out
}
