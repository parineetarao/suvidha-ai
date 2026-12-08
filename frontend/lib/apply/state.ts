/**
 * The data model of the application-preparation flow, and the pure functions that change it.
 *
 * Two parts are stored (sessionStorage, see session-store.ts):
 *   CommonProfile  what is true for the person whatever the scheme, so a second scheme starts prefilled
 *   SchemeState    progress, document statuses and answers for one scheme
 * Checked documents themselves (text, fields, preview) live in memory only and are never stored.
 */
import { DOCUMENT_REGISTRY } from '@/lib/document-readiness/document-registry'
import { mapFieldsToProfile, type ProfileFieldKey } from '@/lib/document-readiness/profile-fields'
import { hasDocumentToCheck } from '@/lib/document-readiness/requirements'
import { toStoredResult } from '@/lib/document-readiness/storage'
import { parseDate } from '@/lib/document-readiness/text-utils'
import {
  DOCUMENT_TYPES,
  type DocumentReadinessResult,
  type DocumentType,
  type FieldKey,
  type StoredDocumentReadiness,
  type TypeMatch,
} from '@/lib/document-readiness/types'
import { type ApplyKit, type KitDocument, type KitField, type NeedKey, type ReadinessRequest } from './api'

export const STEPS = ['consent', 'eligibility', 'documents', 'profile', 'questions', 'review', 'pack', 'handoff'] as const
export type StepId = (typeof STEPS)[number]

/** Details a form asks for that are not eligibility facts. They never leave the device. */
export const DETAIL_KEYS = [
  'full_name', 'date_of_birth', 'father_or_spouse_name', 'pincode', 'account_holder_name', 'bank_name', 'ifsc', 'branch', 'land_owner_name',
] as const
export type DetailKey = (typeof DETAIL_KEYS)[number]

export interface CommonProfile {
  /** Eligibility facts as the form holds them: text, with "yes" / "no" for the two flags. */
  facts: Record<NeedKey, string>
  details: Partial<Record<DetailKey, string>>
}

export type DocStatus = 'scanned' | 'have' | 'missing'

export interface DocState {
  status: DocStatus
  /** 0-100, the only thing about a document that the readiness request carries. */
  score: number
  /** Codes, scores and masked numbers of the last check. */
  scan?: StoredDocumentReadiness & { typeMatch: TypeMatch; detectedType?: DocumentType }
  /** What the consistency check compares between documents. */
  seen?: { name?: string; date_of_birth?: string; state?: string }
  /** Suggestion id -> the user's decision. */
  decided: Record<string, 'used' | 'skipped'>
}

export interface SchemeState {
  step: StepId
  consent: boolean
  docs: Record<string, DocState>
  /** Scheme question key -> answer. */
  answers: Record<string, string>
  /** Profile fields and scheme questions answered with "prefer not to say". */
  skipped: string[]
  confirmations: Record<string, boolean>
}

export const EMPTY_COMMON: CommonProfile = { facts: {}, details: {} }
export const EMPTY_SCHEME: SchemeState = { step: 'consent', consent: false, docs: {}, answers: {}, skipped: [], confirmations: {} }

/** A document ticked as held without a check counts for less than a checked one. */
export const UNCHECKED_SCORE = 70

// --- Documents ---------------------------------------------------------------------------------

export function documentType(doc: KitDocument): DocumentType {
  return (DOCUMENT_TYPES as readonly string[]).includes(doc.doc_type) ? (doc.doc_type as DocumentType) : 'other'
}

/** False for requirements with nothing to photograph or nothing the device can check: those are a tick. */
export function isScannable(doc: KitDocument): boolean {
  const type = documentType(doc)
  return hasDocumentToCheck(type) && DOCUMENT_REGISTRY[type].localCheck !== 'none'
}

/**
 * Hides any long number that could be an identity or account number, keeping its last four
 * characters. Dates, PIN codes, amounts and IFSC codes stay as they are.
 */
export function maskIdNumbers(value: string): string {
  return value
    .replace(/\d(?:[ \-]?\d){7,}/g, (run) => {
      const digits = run.replace(/\D/g, '')
      return /^(\d{2}[ \-]\d{2}[ \-]\d{4}|\d{4}-\d{2}-\d{2})$/.test(run) ? run : `XXXX${digits.slice(-4)}`
    })
    .replace(/\b[A-Za-z]{5}\d{4}[A-Za-z]\b/g, (pan) => `XXXXXX${pan.slice(-4)}`)
}

const DATE = /^(\d{2}\/\d{2}\/\d{4}|\d{4})$/
const VALID_DETAIL: Record<DetailKey, (v: string) => boolean> = {
  full_name: (v) => !/\d{4,}/.test(v),
  father_or_spouse_name: (v) => !/\d{4,}/.test(v),
  account_holder_name: (v) => !/\d{4,}/.test(v),
  land_owner_name: (v) => !/\d{4,}/.test(v),
  bank_name: (v) => !/\d{4,}/.test(v),
  branch: (v) => !/\d{4,}/.test(v),
  date_of_birth: (v) => DATE.test(v),
  pincode: (v) => /^\d{6}$/.test(v),
  ifsc: (v) => /^[A-Z]{4}0[A-Z0-9]{6}$/.test(v),
}

/** What may be stored about a checked document: never its text, its fields or a full number. */
export function toDocState(result: DocumentReadinessResult, previous?: DocState): DocState {
  const wrong = result.typeMatch === 'mismatch'
  const name = result.extractedName?.trim()
  const seen = wrong
    ? undefined
    : {
        name: name && VALID_DETAIL.full_name(name) ? name : undefined,
        date_of_birth: result.fields.date_of_birth?.value,
        state: result.fields.state?.value,
      }
  return {
    status: 'scanned',
    score: result.score,
    scan: { ...toStoredResult(result), typeMatch: result.typeMatch, detectedType: result.detectedType },
    seen,
    decided: previous?.decided ?? {},
  }
}

// --- Prefill suggestions -----------------------------------------------------------------------

export type SuggestionTarget =
  | { kind: 'fact'; key: FactFromDocument }
  | { kind: 'detail'; key: DetailKey }
  | { kind: 'answer'; key: string }

/** The eligibility facts a document can suggest. */
export type FactFromDocument = 'age' | 'gender' | 'state' | 'annual_income' | 'category' | 'disability_percentage'

export interface Suggestion {
  /** "fact:age", "detail:full_name" or "answer:survey_number". */
  id: string
  target: SuggestionTarget
  value: string
}

const TARGETS: Record<ProfileFieldKey, SuggestionTarget> = {
  fullName: { kind: 'detail', key: 'full_name' },
  dateOfBirth: { kind: 'detail', key: 'date_of_birth' },
  fatherOrSpouseName: { kind: 'detail', key: 'father_or_spouse_name' },
  pincode: { kind: 'detail', key: 'pincode' },
  accountHolderName: { kind: 'detail', key: 'account_holder_name' },
  bankName: { kind: 'detail', key: 'bank_name' },
  ifscCode: { kind: 'detail', key: 'ifsc' },
  bankBranch: { kind: 'detail', key: 'branch' },
  landOwnerName: { kind: 'detail', key: 'land_owner_name' },
  age: { kind: 'fact', key: 'age' },
  gender: { kind: 'fact', key: 'gender' },
  state: { kind: 'fact', key: 'state' },
  income: { kind: 'fact', key: 'annual_income' },
  category: { kind: 'fact', key: 'category' },
  disabilityPercentage: { kind: 'fact', key: 'disability_percentage' },
  surveyNumber: { kind: 'answer', key: 'survey_number' },
  landArea: { kind: 'answer', key: 'land_area_acres' },
}

const NUMERIC_FACTS: FactFromDocument[] = ['age', 'annual_income', 'disability_percentage']

function factValue(key: FactFromDocument, raw: string, field?: KitField): string | undefined {
  if (NUMERIC_FACTS.includes(key)) {
    const n = Number(raw.replace(/[,\s]/g, ''))
    return Number.isFinite(n) && n >= 0 ? String(n) : undefined
  }
  const value = key === 'gender' ? raw.toLowerCase() : raw
  // A value the scheme's own list does not have cannot be used for that list.
  if (field?.options.length && !field.options.some((o) => o.value === value)) return undefined
  return value
}

/**
 * What a checked document can suggest for the forms. Only the details the kit lists for this
 * document, nothing from a wrong document, and never an ID number. Each one needs the user's
 * confirmation before it is used (see applySuggestion).
 */
export function suggestionsFromScan(kit: ApplyKit, doc: KitDocument, result: DocumentReadinessResult, today = new Date()): Suggestion[] {
  const allowed = new Set<FieldKey>(doc.prefills)
  const fields = Object.fromEntries(Object.entries(result.fields).filter(([key]) => allowed.has(key as FieldKey)))
  const mapped = mapFieldsToProfile([{ ...result, fields }], today)
  const out: Suggestion[] = []
  for (const [profileKey, field] of Object.entries(mapped) as [ProfileFieldKey, { value: string }][]) {
    const target = TARGETS[profileKey]
    if (!target) continue
    // mapFieldsToProfile falls back to the account holder for the full name; that is offered once, as itself.
    if (profileKey === 'fullName' && !fields.full_name) continue
    let value: string | undefined = field.value.trim()
    if (target.kind === 'fact') value = factValue(target.key, value, kit.profile_fields.find((f) => f.key === target.key))
    else if (target.kind === 'detail') value = VALID_DETAIL[target.key](value) ? value : undefined
    else value = kit.scheme_questions.some((q) => q.key === target.key) && maskIdNumbers(value) === value ? value : undefined
    if (value) out.push({ id: `${target.kind}:${target.key}`, target, value })
  }
  return out
}

/** Uses a confirmed suggestion: facts and details go to the common profile, the rest to this scheme's answers. */
export function applySuggestion(common: CommonProfile, scheme: SchemeState, docKey: string, s: Suggestion): { common: CommonProfile; scheme: SchemeState } {
  const doc = scheme.docs[docKey]
  const docs = doc ? { ...scheme.docs, [docKey]: { ...doc, decided: { ...doc.decided, [s.id]: 'used' as const } } } : scheme.docs
  const skipped = scheme.skipped.filter((key) => key !== s.target.key)
  if (s.target.kind === 'fact') {
    return { common: { ...common, facts: { ...common.facts, [s.target.key]: s.value } }, scheme: { ...scheme, docs, skipped } }
  }
  if (s.target.kind === 'detail') {
    return { common: { ...common, details: { ...common.details, [s.target.key]: s.value } }, scheme: { ...scheme, docs } }
  }
  return { common, scheme: { ...scheme, docs, skipped, answers: { ...scheme.answers, [s.target.key]: s.value } } }
}

// --- Search profile ----------------------------------------------------------------------------

const yesNo = (v: unknown) => (v === true || v === 'yes' ? 'yes' : v === false || v === 'no' ? 'no' : undefined)
const text = (v: unknown) => (typeof v === 'string' && v.trim() ? v.trim() : typeof v === 'number' && Number.isFinite(v) ? String(v) : undefined)

/**
 * The eligibility facts in a profile from the search pages (the `profile` of POST /schemes/understand,
 * or an object keyed like the kit's needs). Everything else in it is dropped.
 */
export function factsFromSearchProfile(profile: Record<string, unknown> | null | undefined): CommonProfile['facts'] {
  const p = profile ?? {}
  const categories = Array.isArray(p.categories) ? p.categories : []
  const candidates: Record<string, string | undefined> = {
    state: text(p.state),
    age: text(p.age),
    gender: text(p.gender)?.toLowerCase(),
    annual_income: text(p.annual_income ?? p.income_annual_inr),
    category: text(p.category ?? categories[0]),
    is_widow: yesNo(p.is_widow),
    is_bpl: yesNo(p.is_bpl),
    disability_percentage: text(p.disability_percentage),
    occupation_group: text(p.occupation_group),
    education_level: text(p.education_level),
    field_of_study: text(p.field_of_study),
  }
  return Object.fromEntries(Object.entries(candidates).filter((entry): entry is [string, string] => entry[1] !== undefined))
}

// --- Readiness request -------------------------------------------------------------------------

function readinessValue(field: KitField, raw: string | undefined): string | number | boolean | undefined {
  const value = raw?.trim()
  if (!value) return undefined
  if (field.type === 'number') {
    const n = Number(value)
    return Number.isFinite(n) ? n : undefined
  }
  if (field.type === 'yesno') return value === 'yes' ? true : value === 'no' ? false : undefined
  if (field.type === 'select' && !field.options.some((o) => o.value === value)) return undefined
  return value
}

/**
 * The whole body of POST /readiness. From the profile it takes only the facts this scheme needs
 * and the user did not decline; from documents a score each; from the questions only which ones
 * have an answer.
 */
export function toReadinessRequest(kit: ApplyKit, common: CommonProfile, scheme: SchemeState, language: string): ReadinessRequest {
  const profile: ReadinessRequest['profile'] = {}
  for (const field of kit.profile_fields) {
    const key = field.key
    if (!kit.needs.includes(key) || scheme.skipped.includes(key)) continue
    const value = readinessValue(field, common.facts[key])
    if (value !== undefined) profile[key] = value
  }
  return {
    profile,
    documents: Object.fromEntries(kit.documents.map((d) => [d.key, Math.max(0, Math.min(100, Number(scheme.docs[d.key]?.score) || 0))])),
    answered: kit.scheme_questions.filter((q) => scheme.answers[q.key]?.trim() && !scheme.skipped.includes(q.key)).map((q) => q.key),
    confirmations: Object.fromEntries(kit.declarations.map((d) => [d.key, !!scheme.confirmations[d.key]])),
    language,
  }
}

/** Day, month and year of a date read from a document, for comparing two documents. */
export function dateKey(value: string | undefined): string | undefined {
  const date = value ? parseDate(value) : undefined
  return date ? `${date.getFullYear()}-${date.getMonth() + 1}-${date.getDate()}` : undefined
}
