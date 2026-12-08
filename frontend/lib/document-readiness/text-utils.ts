/** Converts Devanagari digits (०-९), which the Hindi model often emits, to ASCII digits. */
export function normalizeOcrDigits(text: string): string {
  return text.replace(/[०-९]/g, (d) => String(d.charCodeAt(0) - 0x0966))
}

/** Shapes OCR confuses with digits. Apply only where a character must be a digit, never to names. */
const TO_DIGIT: Record<string, string> = {
  O: '0', o: '0', D: '0', Q: '0', I: '1', i: '1', l: '1', L: '1', '|': '1', '!': '1',
  Z: '2', z: '2', S: '5', s: '5', B: '8', G: '6', b: '6', g: '9', q: '9',
}
/** The reverse, for characters that must be a letter. */
const TO_LETTER: Record<string, string> = { '0': 'O', '1': 'I', '2': 'Z', '5': 'S', '8': 'B', '6': 'G', ']': 'J' }

/** Characters that are, or may stand for, a digit. For use inside a regex character class. */
export const DIGIT_LIKE = '0-9OoDQIilL|!ZzSsBGbgq'

export function toDigits(raw: string): string {
  return raw.replace(/[^0-9]/g, (ch) => TO_DIGIT[ch] ?? ch)
}

/**
 * Reads `raw` against a template where "A" must be a letter, "9" a digit and "*" either.
 * Returns the corrected text and how many characters were corrected, or undefined if it cannot fit.
 */
export function fitTemplate(raw: string, template: string): { value: string; fixes: number } | undefined {
  if (raw.length !== template.length) return undefined
  let value = ''
  let fixes = 0
  for (let i = 0; i < raw.length; i++) {
    const ch = raw[i]
    const isDigit = ch >= '0' && ch <= '9'
    const isUpper = ch >= 'A' && ch <= 'Z'
    const want = template[i]
    if (want === '*' ? isDigit || isUpper : want === '9' ? isDigit : isUpper) {
      value += ch
      continue
    }
    const upper = ch.toUpperCase()
    const fixed = want === '9' ? TO_DIGIT[ch] : upper >= 'A' && upper <= 'Z' ? upper : want === 'A' ? TO_LETTER[ch] : undefined
    if (!fixed) return undefined
    value += fixed
    fixes++
  }
  return { value, fixes }
}

const DOUBLED = /[OoDQ](?=0)|0(?=[OoDQ])|[S](?=[58])|[58](?=S)|B(?=8)|8(?=B)|[Il|](?=1)|1(?=[Il|])|Z(?=2)|2(?=Z)|G(?=6)|6(?=G)/g

/**
 * Where a letter meets a digit, Tesseract sometimes prints one character as both look-alikes
 * ("HDFCO0123456"). Returns the versions of `raw` with one such character dropped.
 */
export function withoutDoubled(raw: string): string[] {
  return [...raw.matchAll(DOUBLED)].map((m) => raw.slice(0, m.index) + raw.slice(m.index + 1))
}

export function textLines(text: string): string[] {
  return text.split(/\r?\n/).map((l) => l.replace(/\s+/g, ' ').trim()).filter(Boolean)
}

export interface FoundDate {
  day: number
  month: number
  year: number
  line: string
}

const MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']
const NUMERIC_DATE = /(?<!\d)([0-3]?\d)\s?[/\-.]\s?([01]?\d)\s?[/\-.]\s?((?:19|20)\d{2})(?!\d)/g
const ISO_DATE = /(?<!\d)((?:19|20)\d{2})-([01]\d)-([0-3]\d)(?!\d)/g
const WORD_DATE = /(?<!\d)([0-3]?\d)(?:st|nd|rd|th)?[\s\-./]*(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*[\s\-./,]*((?:19|20)\d{2})(?!\d)/gi

function realDate(day: number, month: number, year: number): boolean {
  const d = new Date(year, month - 1, day)
  return d.getFullYear() === year && d.getMonth() === month - 1 && d.getDate() === day
}

/** Every calendar-valid date in the text, with the line it was printed on. */
export function findDates(text: string): FoundDate[] {
  const out: FoundDate[] = []
  for (const line of textLines(normalizeOcrDigits(text))) {
    const add = (day: number, month: number, year: number) => {
      if (realDate(day, month, year)) out.push({ day, month, year, line })
    }
    for (const m of line.matchAll(NUMERIC_DATE)) add(+m[1], +m[2], +m[3])
    for (const m of line.matchAll(ISO_DATE)) add(+m[3], +m[2], +m[1])
    for (const m of line.matchAll(WORD_DATE)) add(+m[1], MONTHS.indexOf(m[2].toLowerCase()) + 1, +m[3])
  }
  return out
}

export function formatDate(d: Pick<FoundDate, 'day' | 'month' | 'year'>): string {
  return `${String(d.day).padStart(2, '0')}/${String(d.month).padStart(2, '0')}/${d.year}`
}

/** Reads the DD/MM/YYYY form written by formatDate. */
export function parseDate(value: string): Date | undefined {
  const m = value.match(/^(\d{2})\/(\d{2})\/(\d{4})$/)
  return m && realDate(+m[1], +m[2], +m[3]) ? new Date(+m[3], +m[2] - 1, +m[1]) : undefined
}

/**
 * Masks everything in OCR text that could be an identity or account number, leaving the last
 * four characters. It is deliberately broad: hiding a receipt number is harmless, showing an
 * Aadhaar number is not. Dates, amounts, PIN codes and IFSC codes stay readable.
 */
export function redactIds(text: string): string {
  const mask = (s: string) => {
    const keep = s.length - [...s.matchAll(/[A-Za-z0-9]/g)].slice(-4)[0].index!
    return s.slice(0, s.length - keep).replace(/[A-Za-z0-9|!]/g, 'X') + s.slice(s.length - keep)
  }
  const digits = (s: string) => (s.match(/\d/g) ?? []).length
  return normalizeOcrDigits(text)
    // Long digit runs, whole or split by spaces, dots, slashes or hyphens, including look-alike letters.
    .replace(new RegExp(`(?<![A-Za-z])[${DIGIT_LIKE}](?:[ \\t.\\-/]{0,3}[${DIGIT_LIKE}]){6,}`, 'g'), (s) => {
      // Letters such as "DOB" look like digits too, so some may surround the date.
      const isDate = /^[^0-9]*[0-3]?\d\s?[/\-.]\s?[01]?\d\s?[/\-.]\s?(19|20)\d{2}[^0-9]*$/.test(s)
      return digits(s) >= 5 && !isDate ? mask(s) : s
    })
    // Mixed codes such as PAN, voter ID, driving licence, passport and UDID.
    .replace(/[A-Za-z0-9](?:[ \t\-/]?[A-Za-z0-9]){7,19}/g, (s) => {
      const compact = s.replace(/[^A-Za-z0-9]/g, '')
      if (/^[A-Z]{4}0[A-Z0-9]{6}$/.test(compact)) return s
      return s
        .split(/[ \t]+/)
        .map((part) => (part.length >= 7 && digits(part) >= 3 && /[A-Za-z]/.test(part) ? mask(part) : part))
        .join(' ')
    })
}
