/**
 * Local checks on identity numbers. Every exported validate* function is pure and returns at most
 * the last four characters of a number. The find* functions return the full number; they exist
 * for the validators and type detection only, and their output must not be stored, logged or shown.
 *
 * None of these checks says that a document is genuine. That needs the issuer (UIDAI, the Income
 * Tax Department, a bank and so on).
 */
import type { IdKey, IssueKey, MaskedId, ValidationLevel, ValidatorResult } from './types'
import { DIGIT_LIKE, fitTemplate, normalizeOcrDigits, textLines, toDigits, withoutDoubled } from './text-utils'
import { transliterateName } from './name-matching'

function masked(key: IdKey, value: string, level: ValidationLevel): Partial<Record<IdKey, MaskedId>> {
  return { [key]: { last4: value.slice(-4), valid: level === 'valid' || level === 'format_only', level } }
}

function result(level: ValidationLevel, extracted: ValidatorResult['extracted'] = {}, reasons: IssueKey[] = []): ValidatorResult {
  return { level, extracted, reasons }
}

// --- Aadhaar -----------------------------------------------------------------------------------

// Verhoeff tables. Every Aadhaar number's last digit is a Verhoeff check digit, which catches any
// single misread digit and any swap of two neighbours.
const VERHOEFF_D = [
  [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 2, 3, 4, 0, 6, 7, 8, 9, 5], [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
  [3, 4, 0, 1, 2, 8, 9, 5, 6, 7], [4, 0, 1, 2, 3, 9, 5, 6, 7, 8], [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
  [6, 5, 9, 8, 7, 1, 0, 4, 3, 2], [7, 6, 5, 9, 8, 2, 1, 0, 4, 3], [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
  [9, 8, 7, 6, 5, 4, 3, 2, 1, 0],
]
const VERHOEFF_P = [
  [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 5, 7, 6, 2, 8, 3, 0, 9, 4], [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
  [8, 9, 1, 6, 0, 4, 3, 5, 2, 7], [9, 4, 5, 3, 1, 2, 6, 8, 7, 0], [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
  [2, 7, 9, 3, 8, 0, 6, 4, 1, 5], [7, 0, 4, 6, 9, 1, 3, 2, 5, 8],
]

function verhoeff(digits: string, offset: number): number {
  let c = 0
  for (let i = 0; i < digits.length; i++) c = VERHOEFF_D[c][VERHOEFF_P[(i + offset) % 8][+digits[digits.length - 1 - i]]]
  return c
}

/** The check digit for an 11-digit prefix. Used to build synthetic test numbers. */
export function verhoeffCheckDigit(prefix: string): string {
  return String(VERHOEFF_D[verhoeff(prefix, 1)].indexOf(0))
}

/** True for 12 digits starting with 2-9 whose Verhoeff checksum is right. */
export function isValidAadhaarNumber(digits: string): boolean {
  return /^[2-9]\d{11}$/.test(digits) && verhoeff(digits, 0) === 0
}

// Three groups of four, not attached to more digits on either side, so that part of a 16-digit
// VID is never taken as an Aadhaar number.
const G4 = `[${DIGIT_LIKE}]{4}`
const AADHAAR_CANDIDATE = new RegExp(
  `(?<![0-9][ \\t.\\-]{0,3})(?<![A-Za-z0-9])(${G4})([ \\t.\\-]{0,3})(${G4})[ \\t.\\-]{0,3}(${G4})(?![ \\t.\\-]{0,3}[0-9])(?![A-Za-z])`,
  'g',
)
const VID_CANDIDATE = /(?<!\d)\d{4}[ \t]{0,3}\d{4}[ \t]{0,3}\d{4}[ \t]{0,3}\d{4}(?!\d)/
const MASKED_AADHAAR = /(?<![A-Za-z0-9])[xX*×%#KkOo0]{3,5}[ \t\-]{0,3}[xX*×%#KkOo0]{3,5}[ \t\-]{0,3}(\d{4})(?![ \t]{0,3}\d)/
// Lines whose long number is something else.
const NOT_AADHAAR_LINE =
  /\bvid\b|virtual\s*id|enrol|नामांकन|mobile|phone|\bmob\b|\btel|pin\s*code|a\/c|account|acct|\bcif\b|customer|micr|\buan\b|universal account|udid|receipt|application|certificate\s*no|\bref|registration|ration|\brc\s*no|seat|roll|खाता|खाते|मोबाइल|मोबाईल/i
const AADHAAR_CONTEXT = /aadha+r|uidai|unique\s*identification|आधार|विशिष्ट\s*पहचान|विशिष्ट\s*ओळख/i

interface AadhaarHit {
  digits: string
  checksum: boolean
}

/** Finds the most likely Aadhaar number. Repeated readings of the same number win over one-offs. */
export function findAadhaar(rawText: string): AadhaarHit | undefined {
  const text = normalizeOcrDigits(rawText)
  const hasContext = AADHAAR_CONTEXT.test(text)
  const isBareNumber = !/[a-zऀ-॥॰-ॿ]{4}/i.test(text)
  const votes = new Map<string, number>()
  for (const line of textLines(text)) {
    if (NOT_AADHAAR_LINE.test(line) && !AADHAAR_CONTEXT.test(line)) continue
    for (const m of line.matchAll(AADHAAR_CANDIDATE)) {
      const raw = m[1] + m[3] + m[4]
      if ((raw.match(/\d/g) ?? []).length < 9) continue
      // Other 12-digit numbers are usually printed unbroken, so those need the word Aadhaar nearby.
      const grouped = m[2].length > 0
      if (!grouped && !hasContext && !isBareNumber) continue
      const digits = toDigits(raw)
      if (/^\d{12}$/.test(digits)) votes.set(digits, (votes.get(digits) ?? 0) + 1)
    }
  }
  const ranked = [...votes].sort((a, b) => b[1] - a[1]).map(([digits]) => digits)
  const valid = ranked.find(isValidAadhaarNumber)
  if (valid) return { digits: valid, checksum: true }
  return ranked.length > 0 ? { digits: ranked[0], checksum: false } : undefined
}

/** True for a masked card, which prints XXXX XXXX 1234. */
export function isMaskedAadhaar(rawText: string): boolean {
  return MASKED_AADHAAR.test(normalizeOcrDigits(rawText))
}

export function validateAadhaar(rawText: string): ValidatorResult {
  const hit = findAadhaar(rawText)
  if (hit?.checksum) return result('valid', masked('aadhaar', hit.digits, 'valid'))

  const text = normalizeOcrDigits(rawText)
  const maskedCard = text.match(MASKED_AADHAAR)
  if (maskedCard) return result('format_only', masked('aadhaar', maskedCard[1], 'format_only'))

  if (hit) return result('invalid', masked('aadhaar', hit.digits, 'invalid'), ['aadhaarNumberUnclear'])
  if (VID_CANDIDATE.test(text)) return result('invalid', {}, ['aadhaarVidOnly'])
  return result('unreadable', {}, ['aadhaarNumberNotFound'])
}

// --- Codes with a fixed letter/digit layout ----------------------------------------------------

interface CodeHit {
  value: string
  fixes: number
}

/**
 * Looks for a code of a fixed layout anywhere in the text, correcting look-alike characters only
 * where the layout says which kind of character must be there. Fewest corrections wins.
 */
function findCode(rawText: string, template: string, maxFixes: number, accept: (value: string) => boolean): CodeHit | undefined {
  const size = template.length
  const digitSlots = [...template].flatMap((c, i) => (c === '9' ? [i] : []))
  let best: (CodeHit & { votes: number }) | undefined
  const seen = new Map<string, number>()
  const consider = (raw: string, penalty: number) => {
    // Most digits must really have been read as digits, or ordinary words would qualify.
    const realDigits = digitSlots.filter((k) => raw[k] >= '0' && raw[k] <= '9').length
    if (realDigits < Math.ceil(digitSlots.length * 0.6)) return
    const fit = fitTemplate(raw, template)
    if (!fit || fit.fixes + penalty > maxFixes || !accept(fit.value)) return
    const fixes = fit.fixes + penalty
    const votes = (seen.get(fit.value) ?? 0) + 1
    seen.set(fit.value, votes)
    if (!best || fixes < best.fixes || (fixes === best.fixes && votes > best.votes)) best = { value: fit.value, fixes, votes }
  }
  for (const line of textLines(normalizeOcrDigits(rawText))) {
    // Join up to four neighbouring pieces, because OCR and printers put gaps inside codes.
    const parts = line.split(/[\s\-/:.,;()[{}'"_=]+/).filter(Boolean)
    for (let i = 0; i < parts.length; i++) {
      let joined = ''
      for (let j = i; j < Math.min(parts.length, i + 4) && joined.length < size; j++) {
        joined += parts[j]
        if (joined.length === size) consider(joined, 0)
        else if (joined.length === size + 1) for (const raw of withoutDoubled(joined)) consider(raw, 1)
      }
    }
  }
  return best as CodeHit | undefined
}

// --- PAN ---------------------------------------------------------------------------------------

/** 4th character: the kind of holder. P is an individual. */
const PAN_HOLDER_TYPES = 'PCHFATBLJG'

export function findPan(text: string): CodeHit | undefined {
  return (
    findCode(text, 'AAAAA9999A', 3, (v) => PAN_HOLDER_TYPES.includes(v[3])) ?? findCode(text, 'AAAAA9999A', 0, () => true)
  )
}

/**
 * There is no public PAN checksum, so the best possible level is "format_only".
 * `names` are the printed name and, if known, the profile name.
 */
export function validatePan(text: string, names: (string | undefined)[] = []): ValidatorResult {
  const hit = findPan(text)
  if (!hit) return result('unreadable', {}, ['idNotFound'])
  if (!PAN_HOLDER_TYPES.includes(hit.value[3])) return result('invalid', masked('pan', hit.value, 'invalid'), ['idInvalid'])

  const reasons: IssueKey[] = []
  if (hit.value[3] === 'P') {
    const known = names.map((n) => surnameInitials(n)).filter((s) => s.length > 0)
    if (known.length > 0 && !known.some((s) => s.includes(hit.value[4]))) reasons.push('panSurnameMismatch')
  }
  return result('format_only', masked('pan', hit.value, 'format_only'), reasons)
}

/**
 * Letters the 5th PAN character may be: the surname's initial. A single-word name is its own
 * surname, and where the name ends in an initial (common in South India) any word may be it.
 */
function surnameInitials(name: string | undefined): string {
  const words = transliterateName(name ?? '').toUpperCase().match(/[A-Z]+/g) ?? []
  if (words.length === 0) return ''
  const last = words[words.length - 1]
  return last.length === 1 ? words.map((w) => w[0]).join('') : last[0]
}

// --- Voter ID, driving licence, passport -------------------------------------------------------

export function findVoterId(text: string): CodeHit | undefined {
  return findCode(text, 'AAA9999999', 2, () => true)
}

export function validateVoterId(text: string): ValidatorResult {
  const hit = findVoterId(text)
  return hit ? result('format_only', masked('voter_id', hit.value, 'format_only')) : result('unreadable', {}, ['idNotFound'])
}

const STATE_CODES = new Set(
  'AN AP AR AS BR CG CH DD DL DN GA GJ HP HR JH JK KA KL LA LD MH ML MN MP MZ NL OD OR PB PY RJ SK TG TN TR TS UA UK UP WB'.split(' '),
)

export function findDrivingLicence(text: string): CodeHit | undefined {
  const accept = (v: string) => {
    const year = +v.slice(4, 8)
    return STATE_CODES.has(v.slice(0, 2)) && year >= 1950 && year <= new Date().getFullYear()
  }
  return findCode(text, 'AA9999999999999', 3, accept)
}

export function validateDrivingLicence(text: string): ValidatorResult {
  const hit = findDrivingLicence(text)
  return hit ? result('format_only', masked('driving_licence', hit.value, 'format_only')) : result('unreadable', {}, ['idNotFound'])
}

const PASSPORT_NUMBER = /^[A-PR-WY][1-9]\d{5}[1-9]$/

function mrzCheckDigit(s: string): number {
  const weights = [7, 3, 1]
  const value = (c: string) => (c === '<' ? 0 : c >= 'A' ? c.charCodeAt(0) - 55 : +c)
  return [...s].reduce((sum, c, i) => sum + value(c) * weights[i % 3], 0) % 10
}

/** Second line of the machine-readable zone: number, check digit, then IND and the date of birth. */
function findMrzPassport(text: string): string | undefined {
  for (const line of textLines(text)) {
    const compact = line.replace(/\s/g, '').toUpperCase()
    const m = compact.match(/([A-Z][0-9OIZSB]{7})[<KC(]([0-9OIZSB])[I1L]ND/)
    if (!m) continue
    const number = fitTemplate(m[1], 'A9999999')?.value
    if (number && mrzCheckDigit(`${number}<`) === +toDigits(m[2])) return number
  }
  return undefined
}

export function findPassport(text: string): (CodeHit & { mrz: boolean }) | undefined {
  const mrz = findMrzPassport(text)
  if (mrz && PASSPORT_NUMBER.test(mrz)) return { value: mrz, fixes: 0, mrz: true }
  const hit = findCode(text, 'A9999999', 1, (v) => PASSPORT_NUMBER.test(v))
  return hit && { ...hit, mrz: false }
}

export function validatePassport(text: string): ValidatorResult {
  const hit = findPassport(text)
  if (!hit) return result('unreadable', {}, ['idNotFound'])
  const level = hit.mrz ? 'valid' : 'format_only'
  return result(level, masked('passport', hit.value, level))
}

// --- Bank --------------------------------------------------------------------------------------

const IFSC_LABEL = /\bi?\s?f\s?s\s?c|आई\s?एफ\s?एस|आयएफएस/i

export function findIfsc(rawText: string): string | undefined {
  let loose: string | undefined
  for (const line of textLines(normalizeOcrDigits(rawText))) {
    const exact = line.match(/(?<![A-Z0-9])[A-Z]{4}0[A-Z0-9]{6}(?![A-Z0-9])/)
    const labelled = IFSC_LABEL.test(line)
    const tokens = (line.match(/(?<![A-Za-z0-9])[A-Za-z0-9|]{11,12}(?![A-Za-z0-9])/g) ?? []).flatMap((t) =>
      t.length === 11 ? [t] : labelled ? withoutDoubled(t) : [],
    )
    for (const token of tokens) {
      // Most branch codes are all digits; a few banks use letters, so only tidy mostly-numeric ones.
      const numericBranch = (token.slice(5).match(/\d/g) ?? []).length >= 4
      const fit = fitTemplate(token, numericBranch ? 'AAAA9999999' : 'AAAA9******')
      if (!fit || fit.value[4] !== '0' || fit.fixes > 3) continue
      if (labelled) return fit.value
      if (fit.fixes === 0) loose ??= fit.value
    }
    if (exact) loose ??= exact[0]
  }
  return loose
}

const ACCOUNT_LABEL = /a\s?\/\s?c\b|account\s*(?:no|num|#)|acc(?:t|ount)?\.?\s*no|savings?\s*(?:bank\s*)?a|खाता\s*(?:सं|क्र|नं)|खाते\s*(?:क्र|नं)/i
const NOT_ACCOUNT_LINE = /mobile|phone|\bmob\b|\btel|\bcif\b|customer|micr|pin|aadha+r|आधार|\bpan\b|nominee|ckyc|मोबा|toll|fax/i

export function findAccountNumber(rawText: string): string | undefined {
  const lines = textLines(normalizeOcrDigits(rawText))
  const numberIn = (s: string): string | undefined => {
    const runs = (s.match(new RegExp(`(?<![A-Za-z0-9])[${DIGIT_LIKE}](?:[ \\-]?[${DIGIT_LIKE}]){8,17}(?![A-Za-z0-9])`, 'g')) ?? [])
      .map((r) => r.replace(/[ \-]/g, ''))
      .filter((r) => (r.match(/\d/g) ?? []).length >= r.length * 0.75)
      .map(toDigits)
    return runs.sort((a, b) => b.length - a.length)[0]
  }
  for (let i = 0; i < lines.length; i++) {
    const label = lines[i].match(ACCOUNT_LABEL)
    if (!label) continue
    const after = numberIn(lines[i].slice(label.index! + label[0].length))
    if (after) return after
    const next = lines[i + 1]
    if (next && !NOT_ACCOUNT_LINE.test(next)) {
      const below = numberIn(next)
      if (below) return below
    }
  }
  // No readable label: take a lone 11-18 digit number. Shorter ones are usually MICR or mobile.
  for (const line of lines) {
    if (NOT_ACCOUNT_LINE.test(line)) continue
    const n = numberIn(line)
    if (n && n.length >= 11) return n
  }
  return undefined
}

export function validateBankPassbook(text: string): ValidatorResult {
  const account = findAccountNumber(text)
  const ifsc = findIfsc(text)
  const reasons: IssueKey[] = []
  if (!account) reasons.push('accountNumberNotFound')
  if (!ifsc) reasons.push('ifscNotFound')
  if (!account) return result('unreadable', {}, reasons)
  return result('format_only', masked('account', account, 'format_only'), reasons)
}

// --- Other numbered cards ----------------------------------------------------------------------

export function findUdyam(rawText: string): string | undefined {
  const text = normalizeOcrDigits(rawText).toUpperCase()
  const m = text.match(new RegExp(`U[DO0]Y[A4]M\\s?[-–—_.]?\\s?([A-Z0-9]{2})\\s?[-–—_.]?\\s?([${DIGIT_LIKE}]{2})\\s?[-–—_.]?\\s?([${DIGIT_LIKE}]{7})(?![0-9])`))
  const state = m && fitTemplate(m[1], 'AA')?.value
  if (!m || !state || !STATE_CODES.has(state)) return undefined
  const value = `UDYAM-${state}-${toDigits(m[2])}-${toDigits(m[3])}`
  return /^UDYAM-[A-Z]{2}-\d{2}-\d{7}$/.test(value) ? value : undefined
}

export function validateUdyam(text: string): ValidatorResult {
  const value = findUdyam(text)
  return value ? result('format_only', masked('udyam', value, 'format_only')) : result('unreadable', {}, ['idNotFound'])
}

/** UDID: two state letters and 16 digits. */
export function findUdid(text: string): CodeHit | undefined {
  return findCode(text, 'AA9999999999999999', 3, (v) => STATE_CODES.has(v.slice(0, 2)))
}

/** e-Shram UAN: 12 digits next to its label. It has no public checksum. */
export function findEshramUan(rawText: string): string | undefined {
  const lines = textLines(normalizeOcrDigits(rawText))
  for (let i = 0; i < lines.length; i++) {
    if (!/\buan\b|universal\s*account/i.test(lines[i])) continue
    for (const line of [lines[i], lines[i + 1] ?? '']) {
      const m = line.match(new RegExp(`(?<![0-9A-Za-z])${G4}[ \\-]{0,3}${G4}[ \\-]{0,3}${G4}(?![0-9])`))
      const digits = m && toDigits(m[0].replace(/[ \-]/g, ''))
      if (digits && /^\d{12}$/.test(digits)) return digits
    }
  }
  return undefined
}

export function validateEshram(text: string): ValidatorResult {
  const uan = findEshramUan(text)
  return uan ? result('format_only', masked('eshram', uan, 'format_only')) : result('unreadable', {}, ['idNotFound'])
}

/** MGNREGA job card: state, district, block, panchayat, village / family, e.g. MH-12-034-056-001/123. */
export function findJobCard(rawText: string): string | undefined {
  const D = `[${DIGIT_LIKE}]`
  const re = new RegExp(`(?<![A-Za-z0-9])([A-Za-z]{2})\\s?[-–]\\s?(${D}{2})\\s?[-–]\\s?(${D}{3})\\s?[-–]\\s?(${D}{3})\\s?[-–]\\s?(${D}{3})\\s?[/|]\\s?(${D}{1,6})(?!\\d)`)
  const m = normalizeOcrDigits(rawText).match(re)
  if (!m || !STATE_CODES.has(m[1].toUpperCase())) return undefined
  return [m[1].toUpperCase(), ...m.slice(2).map(toDigits)].join('')
}

export function validateJobCard(text: string): ValidatorResult {
  const value = findJobCard(text)
  return value ? result('format_only', masked('job_card', value, 'format_only')) : result('unreadable', {}, ['idNotFound'])
}

/** Ration card numbers differ by state, so only a labelled number is taken, and only its last four kept. */
export function findRationCardNumber(rawText: string): string | undefined {
  for (const line of textLines(normalizeOcrDigits(rawText))) {
    const m = line.match(/(?:ration\s*card|\brc|\bcard|राशन\s*कार्ड|रेशन\s*कार्ड|शिधापत्रिका)\s*(?:no|number|num|संख्या|क्रमांक|क्र|नंबर)[^A-Za-z0-9]{0,6}([A-Z]{0,4}[ \-]?\d[\d \-]{6,16}\d)/i)
    if (m) return m[1].replace(/[^A-Za-z0-9]/g, '')
  }
  return undefined
}

export { masked as maskedId, result as validatorResult }
