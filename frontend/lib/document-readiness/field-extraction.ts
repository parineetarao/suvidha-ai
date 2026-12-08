/**
 * Reads user-editable suggestions (name, date of birth, income and so on) from OCR text.
 * Pure functions. Names are returned exactly as printed, in whichever script was read.
 * ID numbers are handled in validators.ts and never appear here.
 */
import type { DocumentFields, DocumentType, FieldKey } from './types'
import { findDates, formatDate, normalizeOcrDigits, textLines } from './text-utils'
import { findIfsc } from './validators'

// --- Names -------------------------------------------------------------------------------------

const HEADING =
  /government|govt|india\b|authority|department|aadha+r|income|permanent|account|number|certificate|election|commission|republic|licen[cs]e|passport|driving|bank|branch|ifsc|card|address|birth|\bdob\b|\bdate\b|\bmale\b|female|gender|\bsex\b|father|mother|husband|\bwife\b|signature|nationality|issue|valid|district|taluka|tehsil|village|office|state\b|union|transport|micro|enterprise|ministry|labour|board|school|college|university|panchayat|household|\bhead\b|name|ration|survey|owner|holder|customer|सरकार|आधार|जन्म|पता|पत्ता|प्रमाण|दाखला|आयोग|विभाग|कार्ड|पुरुष|महिला|स्त्री|लिंग|नाम|नाव|दिनांक|जिला|जिल्हा|तालुका|तहसील|बैंक|बँक|खाता|खाते|राज्य|निर्वाचन|लेखा|संख्या|आयकर|पिता|पति|कार्यालय|क्रमांक/i

// Where a name ends when more text follows on the same line.
const NAME_END =
  /\s*(?:[,;:|(]|\b(?:s|d|w|c)\s?\/\s?[o0]\b|\b(?:son|daughter|wife|husband|widow)\s+of\b|\bdob\b|\bdate\b|\bgender\b|\bsex\b|\baged?\b|\br\/o\b|\bresid(?:ent|ing)\s+(?:of|at|in)\b|\bfather|\bmother|\bis\s|\bhas\s|\bwas\s|\bbelongs|\bwhose|\band\b|\bof\s|पुत्र|पुत्री|पत्नी|निवासी|जन्म|लिंग|राहणार|रा\.|यांचे|यांची|यांना|यांच्या|वय\s).*$/i

const HONORIFIC =
  /^(?:(?:shrimati|shri|shree|smt|sri|mrs|mr|ms|miss|kumari|kum|km|dr|sau|श्रीमती|श्री|सौ|कुमारी|कु|डॉ)(?=[\s./]|$)[\s./]*)+/i

/** Returns the printed name at the start of `raw`, or undefined if that text is not a name. */
export function cleanName(raw: string): string | undefined {
  const s = raw.replace(/^[^A-Za-z\u0900-\u097f]+/, '').replace(HONORIFIC, '').replace(NAME_END, '')
  // Bilingual lines hold the same name twice; keep the English one, which profiles are stored in.
  const latin = s.replace(/[^A-Za-z.\s]/g, ' ').replace(/\s+/g, ' ').trim()
  const devanagari = s.replace(/[^\u0900-\u0963\u0970-\u097f.\s]/g, ' ').replace(/\s+/g, ' ').trim()
  const useLatin = (latin.match(/[A-Za-z]/g) ?? []).length >= 4 || devanagari.length < 3
  const name = (useLatin ? latin : devanagari).replace(/^[.\s]+|[.\s]+$/g, '')
  const count = (t: string) => t.replace(/[\s.]/g, '').length
  // Mostly letters: OCR noise is full of symbols and stray digits.
  if (count(name) < 3 || (count(latin) + count(devanagari)) / Math.max(1, count(s)) < 0.8) return undefined
  const words = name.split(' ').filter(Boolean)
  if (words.length > 5 || !words.some((w) => count(w) >= 3)) return undefined
  if (words.filter((w) => count(w) === 1).length > 2) return undefined
  return HEADING.test(name) ? undefined : name
}

const RELATION = /father|husband|mother|guardian|spouse|wife|पिता|पति|माता|आईचे|वडिल|वडील|पती/i
const OTHER_NAME =
  /bank|branch|village|district|school|college|institut|scheme|enterprise|unit\s*name|nominee|father|husband|mother|guardian|spouse|पिता|पति|पती|माता|आईचे|वडिल|वडील|गाव|ग्राम|शाखा|बैंक|बँक/i
const NAME_LABEL = /\bn[ae]me\b|नाम(?=[\s:/.\-]|$)|नाव(?=[\s:/.\-]|$)/i

/** Text after the last label match on the line, or on the lines below when nothing follows it. */
function nameAfterLabel(lines: string[], i: number, label: RegExp): string | undefined {
  const matches = [...lines[i].matchAll(new RegExp(label.source, 'gi'))]
  const last = matches[matches.length - 1]
  // "Name of Head of Household : X" and "नाम / Name : X": the value starts after the colon.
  const rest = lines[i].slice(last.index + last[0].length).replace(/^\s*(?:of|\/|\()[^:]{0,40}:/i, '')
  const same = cleanName(rest)
  if (same) return same
  for (const line of lines.slice(i + 1, i + 3)) {
    const below = cleanName(line)
    if (below) return below
  }
  return undefined
}

interface Found {
  value: string
  /** How directly the value was labelled, 0-1. */
  certainty: number
}

const CERTIFY = [
  /certif\w*\s+(?:is\s+)?that\s+(.{3,90})/i,
  /प्रमाणित\s+किया\s+जाता\s+है\s+कि\s*,?\s*(.{3,90})/,
  /(?:प्रमाणित\s+करण्यात\s+येते|दाखला\s+देण्यात\s+येतो|प्रमाणपत्र\s+देण्यात\s+येते)\s+की\s*,?\s*(.{3,90})/,
]

const AADHAAR_ANCHOR = /d\s?[o0]\s?b\b|date\s*of\s*birth|year\s*of\s*birth|जन्म|\bmale\b|\bfemale\b|पुरुष|महिला/i

const isString = (n: string | undefined): n is string => !!n

function findFullName(lines: string[], type: DocumentType): Found | undefined {
  // Bilingual cards label the name twice; prefer the English line, which profiles are stored in.
  const labelled = lines
    .map((line, i) => (NAME_LABEL.test(line) && !OTHER_NAME.test(line) ? nameAfterLabel(lines, i, NAME_LABEL) : undefined))
    .filter(isString)
  const best = labelled.find((n) => /[A-Za-z]/.test(n)) ?? labelled[0]
  if (best) return { value: best, certainty: 0.9 }
  const flat = lines.join(' ')
  for (const re of CERTIFY) {
    const m = flat.match(re)
    const name = m && cleanName(m[1])
    if (name) return { value: name, certainty: 0.85 }
  }
  if (type === 'aadhaar') {
    // Aadhaar has no "Name" label: the name sits directly above the date of birth, Hindi then English.
    const anchor = lines.findIndex((l) => AADHAAR_ANCHOR.test(l))
    const above = lines.slice(Math.max(0, anchor - 3), Math.max(0, anchor)).reverse().map(cleanName).filter(isString)
    const name = above.find((n) => /[A-Za-z]/.test(n)) ?? above[0]
    if (name) return { value: name, certainty: 0.75 }
  }
  if (type === 'pan_card') {
    // Older PAN cards print the holder, then the father, under the department heading, unlabelled.
    const heading = lines.findIndex((l) => /income\s*tax|आयकर/i.test(l))
    const name = heading < 0 ? undefined : lines.slice(heading + 1, heading + 5).map(cleanName).find(isString)
    if (name) return { value: name, certainty: 0.65 }
  }
  return undefined
}

function findRelationName(lines: string[]): Found | undefined {
  for (let i = 0; i < lines.length; i++) {
    if (!RELATION.test(lines[i]) || !NAME_LABEL.test(lines[i])) continue
    const name = nameAfterLabel(lines, i, NAME_LABEL)
    if (name) return { value: name, certainty: 0.85 }
  }
  const text = lines.join('\n')
  for (const re of [
    /\b[SDWC]\s?[/|]\s?[O0]\b\s*[:.,\-]*\s*([^\n]{3,60})/,
    /\b(?:son|daughter|wife|widow)\s*(?:\/\s*\w+\s*)*of\s+([^\n]{3,60})/i,
    /(?:पुत्र|पुत्री|पत्नी)\s+([^\n]{3,60})/,
  ]) {
    const m = text.match(re)
    const name = m && cleanName(m[1])
    if (name) return { value: name, certainty: 0.8 }
  }
  return undefined
}

// --- Dates -------------------------------------------------------------------------------------

const DOB_LINE = /d\s?[o0]\s?b\b|birth|जन्म/i
const EXPIRY_LINE = /valid(?:ity)?\s*(?:up\s*to|till|until|to\b|thru|\(nt\)|\(tr\)|:)|expir|वैध|समाप्ति/i
const ISSUE_LINE = /issue|\bdated?\b|जारी|दिनांक|दि\.|तारीख/i

function findDob(text: string, type: DocumentType): Found | undefined {
  const thisYear = new Date().getFullYear()
  const dates = findDates(text).filter((d) => d.year >= 1900 && d.year <= thisYear)
  const labelled = dates.find((d) => DOB_LINE.test(d.line))
  if (labelled) return { value: formatDate(labelled), certainty: 0.95 }

  // The label and its date are often on separate lines.
  const lines = textLines(normalizeOcrDigits(text))
  for (let i = 0; i < lines.length - 1; i++) {
    const below = DOB_LINE.test(lines[i]) ? findDates(lines[i + 1])[0] : undefined
    if (below && below.year <= thisYear) return { value: formatDate(below), certainty: 0.85 }
  }
  const yob = normalizeOcrDigits(text).match(/(?:year\s*of\s*birth|y\s?[o0]\s?b\b|जन्म\s*वर्ष)[^0-9\n]{0,15}((?:19|20)\d{2})/i)
  if (yob && +yob[1] <= thisYear) return { value: yob[1], certainty: 0.8 }

  // On these cards an unlabelled date that is not an issue or expiry date is the date of birth.
  if (type === 'aadhaar' || type === 'pan_card') {
    const other = dates.find((d) => !ISSUE_LINE.test(d.line) && !EXPIRY_LINE.test(d.line) && !/download|print|generat/i.test(d.line))
    if (other) return { value: formatDate(other), certainty: 0.6 }
  }
  return undefined
}

function findExpiry(text: string): Found | undefined {
  const labelled = findDates(text).filter((d) => EXPIRY_LINE.test(d.line))
  if (labelled.length === 0) return undefined
  // "Valid from ... to ...": the later date is the expiry.
  const latest = labelled.reduce((a, b) => (new Date(b.year, b.month, b.day) > new Date(a.year, a.month, a.day) ? b : a))
  return { value: formatDate(latest), certainty: 0.85 }
}

function findIssueDate(text: string): Found | undefined {
  const today = new Date()
  const past = findDates(text).filter(
    (d) => new Date(d.year, d.month - 1, d.day) <= today && !DOB_LINE.test(d.line) && !EXPIRY_LINE.test(d.line),
  )
  const labelled = past.find((d) => ISSUE_LINE.test(d.line))
  if (labelled) return { value: formatDate(labelled), certainty: 0.9 }
  return past.length === 1 ? { value: formatDate(past[0]), certainty: 0.6 } : undefined
}

// --- Place -------------------------------------------------------------------------------------

/** Canonical English name (as the profile form uses) and the spellings found on documents. */
const STATES: [string, RegExp][] = [
  ['Andhra Pradesh', /andhra\s*pradesh|आंध्र\s*प्रदेश/i],
  ['Arunachal Pradesh', /arunachal\s*pradesh|अरुणाचल/i],
  ['Assam', /\bassam\b|असम|आसाम/i],
  ['Bihar', /\bbihar\b|बिहार/i],
  ['Chhattisgarh', /chh?att?isgarh|छत्तीसग/i],
  ['Goa', /\bgoa\b|गोवा/i],
  ['Gujarat', /gujarat|गुजरात/i],
  ['Haryana', /haryana|हरियाणा/i],
  ['Himachal Pradesh', /himachal\s*pradesh|हिमाचल/i],
  ['Jharkhand', /jharkhand|झारखंड/i],
  ['Karnataka', /karnataka|कर्नाटक/i],
  ['Kerala', /\bkerala\b|केरल|केरळ/i],
  ['Madhya Pradesh', /madhya\s*pradesh|मध्य\s*प्रदेश/i],
  ['Maharashtra', /maharashtra|महाराष्ट्र/i],
  ['Manipur', /manipur|मणिपुर/i],
  ['Meghalaya', /meghalaya|मेघालय/i],
  ['Mizoram', /mizoram|मिजोरम|मिझोराम/i],
  ['Nagaland', /nagaland|नागालैंड|नागालँड/i],
  ['Odisha', /odisha|orissa|ओडिशा/i],
  ['Punjab', /\bpunjab\b|पंजाब/i],
  ['Rajasthan', /rajasthan|राजस्थान/i],
  ['Sikkim', /sikkim|सिक्किम/i],
  ['Tamil Nadu', /tamil\s*nadu|तमिलनाडु|तामिळनाडू/i],
  ['Telangana', /telangana|तेलंगाना|तेलंगणा/i],
  ['Tripura', /tripura|त्रिपुरा/i],
  ['Uttar Pradesh', /uttar\s*pradesh|उत्तर\s*प्रदेश/i],
  ['Uttarakhand', /uttarakhand|uttaranchal|उत्तराखंड/i],
  ['West Bengal', /west\s*bengal|पश्चिम\s*बंगाल/i],
  ['Delhi', /\bdelhi\b|दिल्ली/i],
]

function findState(text: string): Found | undefined {
  // Issuer headings name a state too, but an address is better evidence of where someone lives.
  const lines = textLines(text)
  const isHeading = (l: string) => /government|govt|सरकार|शासन/i.test(l)
  for (const [group, certainty] of [[lines.filter((l) => !isHeading(l)), 0.85], [lines.filter(isHeading), 0.65]] as const) {
    const flat = group.join(' ')
    const hits = STATES.map(([name, re]) => ({ name, at: flat.search(re) })).filter((h) => h.at >= 0)
    // An address ends with the state, so the last one mentioned wins.
    if (hits.length > 0) return { value: hits.reduce((a, b) => (b.at > a.at ? b : a)).name, certainty }
  }
  return undefined
}

function findPincode(text: string): Found | undefined {
  const t = normalizeOcrDigits(text)
  const labelled = t.match(/(?:pin\s*(?:code)?|पिन\s*(?:कोड)?)[^0-9\n]{0,8}([1-9]\d{2}\s?\d{3})(?!\d)/i)
  if (labelled) return { value: labelled[1].replace(/\s/g, ''), certainty: 0.95 }
  for (const line of textLines(t)) {
    const m = line.match(/[,\-–\s]([1-9]\d{5})(?![\d/])\s*\.?$/)
    if (m && STATES.some(([, re]) => re.test(line))) return { value: m[1], certainty: 0.85 }
  }
  return undefined
}

// --- Other fields ------------------------------------------------------------------------------

function findGender(text: string): Found | undefined {
  const short = text.match(/(?:\bsex|gender|लिंग)[^A-Za-z\n]{0,12}(?:(?:gender|sex)[^A-Za-z\n]{0,4})?([MFT])\b/i)
  if (short) return { value: { M: 'male', F: 'female' }[short[1].toUpperCase()] ?? 'other', certainty: 0.85 }
  if (/transgender|तृतीय\s*लिंग/i.test(text)) return { value: 'other', certainty: 0.85 }
  const female = /\bfemale\b|महिला|स्त्री/i.test(text)
  const male = /\bmale\b|पुरुष/i.test(text)
  return female === male ? undefined : { value: female ? 'female' : 'male', certainty: 0.9 }
}

/** Bank, the spellings found in print, and the first four letters of its IFSC. */
const BANKS: [string, RegExp, string][] = [
  ['State Bank of India', /state\s*bank\s*of\s*india|\bsbi\b|भारतीय\s*स्टेट\s*बैंक|स्टेट\s*बँक/i, 'SBIN'],
  ['Bank of Maharashtra', /bank\s*of\s*maharashtra|(?:बैंक|बँक)\s*ऑफ\s*महाराष्ट्र/i, 'MAHB'],
  ['Punjab National Bank', /punjab\s*national\s*bank|पंजाब\s*नैशनल/i, 'PUNB'],
  ['Bank of Baroda', /bank\s*of\s*baroda|(?:बैंक|बँक)\s*ऑफ\s*ब/i, 'BARB'],
  ['Union Bank of India', /union\s*bank\s*of\s*india|यूनियन\s*बैंक/i, 'UBIN'],
  ['Central Bank of India', /central\s*bank\s*of\s*india|सेंट्रल\s*बैंक/i, 'CBIN'],
  ['Bank of India', /bank\s*of\s*india|बैंक\s*ऑफ\s*इंडिया/i, 'BKID'],
  ['Canara Bank', /canara\s*bank|केनरा\s*बैंक/i, 'CNRB'],
  ['Indian Overseas Bank', /indian\s*overseas\s*bank/i, 'IOBA'],
  ['Indian Bank', /\bindian\s*bank\b|इंडियन\s*बैंक/i, 'IDIB'],
  ['UCO Bank', /\buco\s*bank/i, 'UCBA'],
  ['Punjab and Sind Bank', /punjab\s*(?:and|&)\s*sind\s*bank/i, 'PSIB'],
  ['HDFC Bank', /hdfc\s*bank/i, 'HDFC'],
  ['ICICI Bank', /icici\s*bank/i, 'ICIC'],
  ['Axis Bank', /axis\s*bank/i, 'UTIB'],
  ['Kotak Mahindra Bank', /kotak/i, 'KKBK'],
  ['IDBI Bank', /idbi\s*bank/i, 'IBKL'],
  ['Yes Bank', /\byes\s*bank/i, 'YESB'],
  ['IndusInd Bank', /indusind/i, 'INDB'],
  ['Federal Bank', /federal\s*bank/i, 'FDRL'],
  ['Bandhan Bank', /bandhan/i, 'BDBL'],
  ['India Post Payments Bank', /india\s*post\s*payments?/i, 'IPOS'],
]

/** The bank printed on the page, or undefined. */
export function findBankName(text: string): string | undefined {
  return BANKS.find(([, re]) => re.test(text))?.[0]
}

function findBranch(lines: string[]): Found | undefined {
  for (const line of lines) {
    const m = line.match(/(?:\bbranch|शाखा)\s*(?:name|नाव|का\s*नाम)?\s*[:\-]\s*([A-Za-z\u0900-\u0963][A-Za-z\u0900-\u0963 .]{2,40})/i)
    const value = m?.[1].replace(/\s*\b(?:ifsc|code|micr|phone).*$/i, '').trim()
    if (value && value.length >= 3) return { value, certainty: 0.85 }
  }
  return undefined
}

const AMOUNT = /(?<![\d/.\-])(\d{1,3}(?:[,.]\s?\d{2,3})+|\d{4,8})(?:\.\d{2})?(?!\d|[,/]\s?\d)/g

function readAmount(s: string): number | undefined {
  for (const m of s.matchAll(AMOUNT)) {
    const bare = /^\d+$/.test(m[1])
    // "1,18,000.00": drop the paise before removing separators.
    const n = +m[1].replace(/\.\d{2}$/, '').replace(/[^\d]/g, '')
    // A bare 1900-2099 next to "income" is nearly always the financial year.
    if (n >= 1000 && n <= 99999999 && !(bare && n >= 1900 && n <= 2099)) return n
  }
  return undefined
}

function findIncome(lines: string[]): Found | undefined {
  const INCOME = /income|आय(?=[\s:.]|$)|उत्पन्न|आमदनी/i
  const CURRENCY = /(?:\brs\b\.?|₹|\binr\b|रु\.?|रुपये|रूपये)\s*/i
  for (const onlyCurrency of [true, false]) {
    for (let i = 0; i < lines.length; i++) {
      if (!INCOME.test(lines[i])) continue
      const near = [lines[i].slice(lines[i].search(INCOME)), lines[i + 1] ?? '', lines[i + 2] ?? '']
      for (const s of near) {
        const at = s.search(CURRENCY)
        if (onlyCurrency && at < 0) continue
        const n = readAmount(normalizeOcrDigits(onlyCurrency ? s.slice(at) : s))
        if (n) return { value: String(n), certainty: onlyCurrency ? 0.9 : 0.65 }
      }
    }
  }
  return undefined
}

function findSurveyNumber(text: string): Found | undefined {
  const m = normalizeOcrDigits(text).match(
    /(?:\bsurvey|\bgat|\bgut|\bkhasra|\bplot|सर्वे|सर्व्हे|भूमापन|गट|खसरा)\s*(?:\/\s*\S+\s*)?(?:no|number|num|नंबर|नं|क्रमांक|क्र|संख्या|सं)?[^0-9\n]{0,20}(\d{1,5}(?:\s?[/\-]\s?[0-9A-Za-z\u0905-\u0939]{1,4}){0,3})/i,
  )
  return m ? { value: m[1].replace(/\s/g, ''), certainty: 0.85 } : undefined
}

function findLandArea(text: string): Found | undefined {
  const m = normalizeOcrDigits(text).match(
    /(?:\barea|क्षेत्र|रकबा)[^0-9\n]{0,30}(\d{1,4}(?:[.,]\d{1,4}){0,2})\s*(hect\w*|\bha\b|हेक्टर|हेक्टेयर|हे\.?|acres?|एकड|एकर|guntha|गुंठ)?/i,
  )
  if (!m) return undefined
  // 7/12 extracts print hectare.are.square-metre, e.g. 1.20.00
  const parts = m[1].replace(/,/g, '.').split('.')
  const value = parts.length === 3 ? `${+parts[0]}.${parts[1]}` : parts.join('.')
  const unit = /acre|एक/i.test(m[2] ?? '') ? 'acre' : /gunth|गुंठ/i.test(m[2] ?? '') ? 'guntha' : 'hectare'
  return { value: `${value} ${unit}`, certainty: m[2] || parts.length === 3 ? 0.85 : 0.55 }
}

function findLandOwner(lines: string[]): Found | undefined {
  const OWNER =
    /(?:\bowner|occupant|khatedar|land\s*holder|भोगवटादार|खातेदार|खातेधारक|भूस्वामी|मालक)[^\s:]*(?:\s*(?:name|नाव|का\s*नाम|चे\s*नाव))?/i
  for (let i = 0; i < lines.length; i++) {
    const name = OWNER.test(lines[i]) ? nameAfterLabel(lines, i, OWNER) : undefined
    if (name) return { value: name, certainty: 0.8 }
  }
  return undefined
}

/** Ids follow CATEGORIES in backend/app/services/vocab.py, plus EWS, which schemes do not filter on yet. */
const CATEGORIES: [string, RegExp][] = [
  ['ST', /schedu\w*\s*tribe|अनुसूचित\s*(?:जनजाति|जमात|जमाती)|\(\s*S\.?T\.?\s*\)/i],
  ['SC', /schedu\w*\s*caste|अनुसूचित\s*(?:जाति|जाती)|\(\s*S\.?C\.?\s*\)/i],
  ['OBC', /other\s*backward|अन्य\s*पिछड|इतर\s*मागास|\bO\.?B\.?C\b/i],
  ['EWS', /economically\s*weaker|\bEWS\b|आर्थिक(?:दृष्ट्या|\s*रूप\s*से)/i],
]

function findCategory(text: string): Found | undefined {
  // NFD and no nukta, so both encodings of letters such as ड़ compare equal.
  const flat = textLines(text).join(' ').normalize('NFD').replace(/\u093c/g, '')
  // Certificates cite the SC and ST orders as boilerplate, so prefer the words after "belongs to".
  const at = flat.search(/belongs?\s*to|category|प्रवर्ग|वर्ग|संबंधित/i)
  for (const [part, certainty] of [[at >= 0 ? flat.slice(at, at + 220) : '', 0.85], [flat, 0.65]] as const) {
    const hits = CATEGORIES.map(([id, re]) => ({ id, at: part.search(re) })).filter((h) => h.at >= 0)
    if (hits.length > 0) return { value: hits.reduce((a, b) => (b.at < a.at ? b : a)).id, certainty }
  }
  return undefined
}

const AUTHORITY =
  /(?:naib\s*|nayab\s*|additional\s*|executive\s*)?(?:t[ae]h?sild[ae]r|mamlatdar)|sub[\s\-]*divisional\s*(?:officer|magistrate)|(?:deputy\s*|district\s*|additional\s*)?(?:collector|magistrate)|deputy\s*commissioner|revenue\s*(?:officer|inspector)|chief\s*medical\s*officer|civil\s*surgeon|medical\s*(?:board|authority|superintendent)|(?:sub[\s\-]*)?registrar(?:\s*of\s*(?:births?\s*(?:and|&)\s*deaths?|marriages?))?|(?:नायब\s*)?(?:तहसी|तहसि)लदार|उपविभागीय\s*अधिकारी|उप\s*जिलाधिकारी|जिलाधिकारी|जिल्हाधिकारी|निबंधक|रजिस्ट्रार|तलाठी/i

function findAuthority(text: string): Found | undefined {
  const m = text.match(AUTHORITY)
  return m ? { value: m[0].replace(/\s+/g, ' ').trim(), certainty: 0.85 } : undefined
}

function findDisabilityPercentage(text: string): Found | undefined {
  const lines = textLines(normalizeOcrDigits(text))
  const RELEVANT = /disab|impair|दिव्यांग|विकलांग|अपंग|percent|प्रतिशत|टक्के/i
  for (let i = 0; i < lines.length; i++) {
    if (!RELEVANT.test(`${lines[i - 1] ?? ''} ${lines[i]}`)) continue
    const m =
      lines[i].match(/(?<![\d.])(\d{1,3})(?:\.\d+)?\s*(?:%|percent|per\s*cent|प्रतिशत|टक्के)/i) ??
      lines[i].match(/percentage[^0-9]{0,25}(\d{1,3})(?!\d)/i)
    if (m && +m[1] >= 1 && +m[1] <= 100) return { value: String(+m[1]), certainty: 0.85 }
  }
  return undefined
}

// --- Assembly ----------------------------------------------------------------------------------

const PERSON: FieldKey[] = ['full_name', 'date_of_birth', 'gender', 'state', 'pincode', 'father_or_spouse_name']
const CERTIFICATE: FieldKey[] = [...PERSON, 'issuing_authority', 'issue_date', 'expiry_date']

const FIELDS_BY_TYPE: Partial<Record<DocumentType, FieldKey[]>> = {
  aadhaar: PERSON,
  pan_card: ['full_name', 'date_of_birth', 'father_or_spouse_name'],
  voter_id: PERSON,
  driving_licence: [...PERSON, 'expiry_date'],
  passport: ['full_name', 'date_of_birth', 'gender', 'expiry_date'],
  // The only state and PIN code on a passbook are often the branch's, so they are not suggested.
  bank_passbook: ['account_holder_name', 'ifsc', 'bank_name', 'branch'],
  income_certificate: [...CERTIFICATE, 'annual_income'],
  caste_certificate: [...CERTIFICATE, 'category'],
  domicile_certificate: CERTIFICATE,
  ration_card: ['full_name', 'state', 'pincode', 'issue_date'],
  land_record: ['survey_number', 'land_area', 'land_owner_name', 'state', 'issue_date'],
  disability_certificate: [...CERTIFICATE, 'disability_percentage'],
  birth_certificate: CERTIFICATE,
  // The people named here may not be the applicant, so no name is suggested.
  death_certificate: ['state', 'issuing_authority', 'issue_date'],
  marriage_certificate: ['state', 'issuing_authority', 'issue_date'],
  marksheet: ['full_name', 'date_of_birth', 'issue_date'],
  bonafide_letter: ['full_name', 'date_of_birth', 'issue_date'],
  eshram_card: ['full_name', 'date_of_birth', 'gender', 'father_or_spouse_name'],
  job_card: ['full_name', 'father_or_spouse_name', 'state', 'category'],
  udyam_registration: ['state', 'pincode', 'issue_date'],
}

export function extractFields(text: string, type: DocumentType, ocrConfidence = 80): DocumentFields {
  const lines = textLines(text)
  const finders: Record<FieldKey, () => Found | undefined> = {
    full_name: () => findFullName(lines, type),
    account_holder_name: () => findFullName(lines, type),
    father_or_spouse_name: () => findRelationName(lines),
    date_of_birth: () => findDob(text, type),
    gender: () => findGender(text),
    state: () => findState(text),
    pincode: () => findPincode(text),
    ifsc: () => {
      const value = findIfsc(text)
      return value ? { value, certainty: 0.95 } : undefined
    },
    bank_name: () => {
      const printed = findBankName(text)
      if (printed) return { value: printed, certainty: 0.95 }
      const prefix = findIfsc(text)?.slice(0, 4)
      const fromIfsc = BANKS.find(([, , code]) => code === prefix)?.[0]
      return fromIfsc ? { value: fromIfsc, certainty: 0.8 } : undefined
    },
    branch: () => findBranch(lines),
    survey_number: () => findSurveyNumber(text),
    land_area: () => findLandArea(text),
    land_owner_name: () => findLandOwner(lines),
    category: () => findCategory(text),
    issuing_authority: () => findAuthority(text),
    issue_date: () => findIssueDate(text),
    expiry_date: () => findExpiry(text),
    annual_income: () => findIncome(lines),
    disability_percentage: () => findDisabilityPercentage(text),
  }
  const fields: DocumentFields = {}
  for (const key of FIELDS_BY_TYPE[type] ?? []) {
    const found = finders[key]()
    if (!found) continue
    const confidence = Math.round(found.certainty * (0.5 + Math.min(100, Math.max(0, ocrConfidence)) / 200) * 100) / 100
    fields[key] = { value: found.value, confidence, source: type }
  }
  return fields
}

/** The field that holds the name to compare with the profile. */
export function nameField(type: DocumentType): FieldKey | undefined {
  if (type === 'bank_passbook') return 'account_holder_name'
  if (type === 'land_record') return 'land_owner_name'
  return FIELDS_BY_TYPE[type]?.includes('full_name') ? 'full_name' : undefined
}
