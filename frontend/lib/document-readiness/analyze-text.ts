import { detectDocumentType, DOCUMENT_REGISTRY } from './document-registry'
import { extractFields, nameField } from './field-extraction'
import { compareNames } from './name-matching'
import { bandFor, scoreDocument } from './readiness-score'
import { parseDate, redactIds } from './text-utils'
import type { DocumentCheck, DocumentIssue, DocumentReadinessResult, DocumentType, FieldKey, ImageQualityCode, IssueKey } from './types'

/** The part of the user's profile a document is compared with. */
export interface ProfileForCheck {
  name?: string
}

export interface AnalyzeTextInput {
  /** All OCR text, including repeated readings of the same lines. */
  text: string
  /** The text to show the user, if different. It is masked either way. */
  displayText?: string
  documentType: DocumentType
  ocrConfidence?: number
  quality?: ImageQualityCode[]
  profile?: ProfileForCheck
}

const CRITICAL = new Set<IssueKey>([
  'docTypeMismatch', 'textTooShort', 'aadhaarNumberNotFound', 'aadhaarVidOnly', 'idNotFound', 'idInvalid', 'accountNumberNotFound',
  'landIdentifierNotFound', 'photoNotSuitable',
])
const toIssue = (code: IssueKey): DocumentIssue => ({ code, severity: CRITICAL.has(code) ? 'critical' : 'warning' })

const MIN_TEXT = 15
const YEAR_MS = 365.25 * 24 * 3600 * 1000

/** The type whose rules apply: the detected one when the request accepts several, or was the wrong one. */
function subjectType(expected: DocumentType, detected?: DocumentType): DocumentType {
  return detected ?? expected
}

/** Turns OCR text into a full result. Pure: the demo samples, unit tests and benchmark all use it. */
export function analyzeText(input: AnalyzeTextInput): DocumentReadinessResult {
  const { text, documentType, ocrConfidence, quality = [], profile } = input
  const info = DOCUMENT_REGISTRY[documentType]
  const isPhoto = info.localCheck === 'photo'
  const base = {
    documentType, ocrConfidence, quality,
    extractedText: redactIds(input.displayText ?? text),
    completedAt: new Date().toISOString(),
  }

  if (!isPhoto && text.replace(/\s/g, '').length < MIN_TEXT) {
    return finish({
      ...base, typeMatch: 'unknown', status: 'unclear', confidence: 'low', level: 'unreadable', fields: {}, ids: {},
      checks: [{ key: 'readable', passed: false }], issues: [toIssue('textTooShort')], score: 0, band: 'fix',
    })
  }

  const { detectedType, typeMatch } = detectDocumentType(text, documentType)
  const subject = subjectType(documentType, detectedType)
  const fields = extractFields(text, subject, ocrConfidence)
  const validation = DOCUMENT_REGISTRY[subject].validate({ text, fields, profileName: profile?.name })

  const issues: IssueKey[] = []
  if (typeMatch === 'mismatch') {
    // One clear message. Details about the wrong document would only distract.
    issues.push('docTypeMismatch')
  } else {
    if (typeMatch === 'unknown' && expectsText(documentType)) issues.push('typeUnconfirmed')
    issues.push(...validation.reasons)
    const nameKey = nameField(subject)
    if (nameKey && !fields[nameKey]) issues.push('nameUnreadable')
    if (subject === 'aadhaar' && !fields.date_of_birth) issues.push('dobNotFound')
    if (subject === 'land_record' && fields.land_owner_name?.value.split(' ').some((w) => w.replace(/\./g, '').length === 1)) {
      issues.push('ownerNameInitials')
    }
  }

  const checks: DocumentCheck[] = [{ key: 'readable', passed: true }]
  if (expectsText(documentType)) checks.push({ key: 'type', passed: typeMatch === 'match' })
  if (DOCUMENT_REGISTRY[subject].localCheck !== 'none') {
    checks.push({ key: 'format', passed: validation.level === 'valid' || validation.level === 'format_only' })
  }
  if (validation.level === 'valid') checks.push({ key: 'checksum', passed: true })
  else if (validation.reasons.includes('aadhaarNumberUnclear')) checks.push({ key: 'checksum', passed: false })

  const issued = subject === 'income_certificate' ? parseDate(fields.issue_date?.value ?? '') : undefined
  const expires = parseDate(fields.expiry_date?.value ?? '')
  if (issued || expires) {
    const outdated = !!issued && Date.now() - issued.getTime() > YEAR_MS
    const expired = !!expires && Date.now() > expires.getTime() + 24 * 3600 * 1000
    checks.push({ key: 'date', passed: !outdated && !expired })
    if (typeMatch !== 'mismatch') {
      if (outdated) issues.push('certificateOutdated')
      if (expired) issues.push('documentExpired')
    }
  }

  const nameKey = nameField(subject)
  return finish(
    {
      ...base, detectedType, typeMatch, status: 'ready', confidence: 'high', level: validation.level, fields, ids: validation.extracted,
      checks, issues: [...new Set(issues)].map(toIssue), score: 0, band: 'fix', extractedName: nameKey && fields[nameKey]?.value,
    },
    profile?.name,
  )
}

function expectsText(type: DocumentType): boolean {
  const info = DOCUMENT_REGISTRY[type]
  return info.keywords.length > 0 || !!info.accepts
}

/** Fills in everything that depends on the name: its check and issue, status, confidence and score. */
function finish(r: DocumentReadinessResult, profileName?: string): DocumentReadinessResult {
  const label = compareNames(profileName, r.extractedName).label
  const checks = r.checks.filter((c) => c.key !== 'name')
  const issues = r.issues.filter((i) => i.code !== 'nameMismatch')
  if (label !== 'insufficient') checks.push({ key: 'name', passed: label !== 'mismatch' })
  if (label === 'mismatch' && r.typeMatch !== 'mismatch') issues.push(toIssue('nameMismatch'))

  const status = r.status === 'unclear' || r.status === 'error' ? r.status : issues.length > 0 ? 'warning' : 'ready'
  const confidence =
    status === 'unclear' || issues.some((i) => i.severity === 'critical') ? 'low'
    : issues.length >= 2 || (r.ocrConfidence ?? 100) < 55 ? 'medium'
    : 'high'
  const next = { ...r, checks, issues, status, confidence } as DocumentReadinessResult
  const score = scoreDocument(next, label)
  return { ...next, score, band: bandFor(score) }
}

/** Re-checks a result after the user corrected the name, or entered their profile name. */
export function recheckName(r: DocumentReadinessResult, profileName: string | undefined, correctedName?: string): DocumentReadinessResult {
  if (correctedName === undefined) return finish(r, profileName)
  const key = nameField(subjectType(r.documentType, r.detectedType))
  const fields = key ? { ...r.fields, [key]: { value: correctedName, confidence: 1, source: r.fields[key]?.source ?? r.documentType } } : r.fields
  const issues = r.issues.filter((i) => i.code !== 'nameUnreadable' || !correctedName)
  return finish({ ...r, fields, issues, extractedName: correctedName, nameManuallyCorrected: true }, profileName)
}

/** Applies the user's correction of a suggested field. An empty value removes it. */
export function correctField(r: DocumentReadinessResult, key: FieldKey, value: string): DocumentReadinessResult {
  const fields = { ...r.fields }
  if (value) fields[key] = { value, confidence: 1, source: fields[key]?.source ?? r.documentType }
  else delete fields[key]
  return { ...r, fields }
}
