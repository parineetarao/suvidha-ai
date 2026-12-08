import { analyzeText, type ProfileForCheck } from './analyze-text'
import { DOCUMENT_REGISTRY, scoreTypes } from './document-registry'
import { assessImageQuality } from './image-quality'
import { adaptiveThreshold, crop, deskew, estimateSkew, pad, prepareForOcr, resize, rotate, stretchContrast, type GrayImage, type Rect, type Rotation } from './image-ops'
import type { OcrEngine, OcrPage, OcrWord } from './ocr-engine'
import { DIGIT_LIKE } from './text-utils'
import type { DocumentReadinessResult, DocumentType, OCRStageUpdate } from './types'

export interface SourceImage {
  /** Already upright per EXIF and scaled to targetSize(). */
  gray: GrayImage
  /** Size of the uploaded image before scaling. */
  original: { width: number; height: number }
}

const DIGITS = '0123456789Xx '
const CODES = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-/ '
const DIGIT_TYPES = new Set<DocumentType>(['aadhaar', 'eshram_card', 'bank_passbook'])
const MAX_LINES = 6

export async function analyzeImage(
  source: SourceImage,
  engine: OcrEngine,
  documentType: DocumentType,
  profile?: ProfileForCheck,
  onStage?: (update: OCRStageUpdate) => void,
): Promise<DocumentReadinessResult> {
  return (await readDocument(source, engine, documentType, profile, onStage)).result
}

/**
 * The shared pipeline after decoding: quality, rotation, full reading, a focused second reading of
 * the lines that hold numbers, and, only if the key detail is still missing, a third reading of a
 * thresholded copy. Runs unchanged in the browser and in scripts/ocr-selftest.mjs.
 *
 * `rawText` is unmasked. Only the benchmark reads it, to compare full synthetic numbers; the app
 * calls analyzeImage, which drops it.
 */
export async function readDocument(
  source: SourceImage,
  engine: OcrEngine,
  documentType: DocumentType,
  profile?: ProfileForCheck,
  onStage: (update: OCRStageUpdate) => void = () => {},
): Promise<{ result: DocumentReadinessResult; rawText: string }> {
  onStage({ stageKey: 'preparing_image', progress: 8 })
  const quality = assessImageQuality(source.gray, source.original)
  const base = prepareForOcr(source.gray)

  onStage({ stageKey: 'reading_document', progress: 35 })
  const { image, page } = await readUpright(base, engine, DOCUMENT_REGISTRY[documentType].localCheck === 'photo')
  // Repeated readings of the same lines: used for the checks, but not shown to the user.
  const extra: string[] = []
  const rawText = () => [page.text, ...extra].join('\n')
  const evaluate = () =>
    analyzeText({ text: rawText(), displayText: page.text, documentType, ocrConfidence: page.confidence, quality, profile })
  let result = evaluate()

  const subject = result.detectedType ?? documentType
  const { localCheck } = DOCUMENT_REGISTRY[subject]
  if (localCheck === 'photo' || localCheck === 'none') return { result, rawText: rawText() }

  // A passed checksum proves the number was read correctly. Anything else gets a second look.
  if (result.level !== 'valid' && localCheck !== 'text') {
    onStage({ stageKey: 'reading_document', progress: 65 })
    extra.push(...(await rereadNumbers(image, page, engine, DIGIT_TYPES.has(subject) ? DIGITS : CODES, DOCUMENT_REGISTRY[subject].template)))
    result = evaluate()
  }
  if (result.level === 'invalid' || result.level === 'unreadable' || result.typeMatch === 'unknown') {
    onStage({ stageKey: 'reading_document', progress: 80 })
    const second = await engine.readPage(adaptiveThreshold(image), localCheck === 'text' ? 'all' : 'eng')
    extra.push(second.text)
    result = evaluate()
  }
  onStage({ stageKey: 'checking_issues', progress: 96 })
  return { result, rawText: rawText() }
}

// --- Rotation ----------------------------------------------------------------------------------

/** How much sensible text a reading holds: confident words, and words that belong to a known document. */
function readingScore(page: OcrPage): number {
  const words = page.lines.flat().filter((w) => w.confidence >= 70 && /[A-Za-zऀ-ॿ]{3,}|\d{4,}/.test(w.text)).length
  return words + 5 * Math.max(0, ...Object.values(scoreTypes(page.text)))
}

const CLEARLY_UPRIGHT = 25

const MIN_SKEW = 0.4

function straighten(img: GrayImage): GrayImage {
  const angle = estimateSkew(img)
  return Math.abs(angle) < MIN_SKEW ? img : deskew(img, angle)
}

async function readUpright(base: GrayImage, engine: OcrEngine, isPhoto: boolean): Promise<{ image: GrayImage; page: OcrPage }> {
  const straight = straighten(base)
  const page = await engine.readPage(straight, 'all')
  const score = readingScore(page)
  if (isPhoto || score >= CLEARLY_UPRIGHT) return { image: straight, page }

  // Try the other directions on a smaller copy, then read the best one properly.
  const small = resize(base, 0.6)
  let best: { degrees: Rotation; score: number } = { degrees: 0, score }
  for (const degrees of [180, 90, 270] as const) {
    const candidate = readingScore(await engine.readPage(rotate(small, degrees), 'all'))
    if (candidate > best.score) best = { degrees, score: candidate }
    if (candidate >= CLEARLY_UPRIGHT) break
  }
  if (best.degrees === 0) return { image: straight, page }
  const image = straighten(rotate(base, best.degrees))
  return { image, page: await engine.readPage(image, 'all') }
}

// --- Second pass -------------------------------------------------------------------------------

const LINE_HEIGHT = 48

function union(words: OcrWord[]): Rect {
  const left = Math.min(...words.map((w) => w.box.left))
  const top = Math.min(...words.map((w) => w.box.top))
  return {
    left, top,
    width: Math.max(...words.map((w) => w.box.left + w.box.width)) - left,
    height: Math.max(...words.map((w) => w.box.top + w.box.height)) - top,
  }
}

const digitShare = (s: string) => (s.match(new RegExp(`[${DIGIT_LIKE}]`, 'g')) ?? []).length / Math.max(1, s.length)

/**
 * Reads the number-like part of each promising line again, enlarged and limited to the characters
 * an ID can contain. The words before it are kept, because labels say what a number is.
 */
async function rereadNumbers(image: GrayImage, page: OcrPage, engine: OcrEngine, whitelist: string, template?: string): Promise<string[]> {
  const isNumberWord = (w: OcrWord) => /\d/.test(w.text) && (whitelist === CODES || digitShare(w.text) >= 0.5)
  const candidates = page.lines
    .map((words) => {
      const first = words.findIndex(isNumberWord)
      const last = words.findLastIndex(isNumberWord)
      const run = first < 0 ? [] : words.slice(first, last + 1)
      const digits = run.map((w) => w.text).join('').replace(/\D/g, '').length
      return { label: words.slice(0, Math.max(0, first)).map((w) => w.text).join(' '), run, digits }
    })
    .filter((c) => c.digits >= 4)
    .sort((a, b) => b.digits - a.digits)
    .slice(0, MAX_LINES)

  const out: string[] = []
  for (const { label, run } of candidates) {
    const box = union(run)
    const margin = Math.round(box.height * 0.25)
    const cut = crop(image, { left: box.left - margin, top: box.top - margin, width: box.width + margin * 2, height: box.height + margin * 2 })
    const scaled = resize(cut, Math.min(4, Math.max(0.5, LINE_HEIGHT / cut.height)))
    const line = pad(stretchContrast(scaled), 12)
    const text = await engine.readLine(line, /f\s?s\s?c/i.test(label) ? CODES : whitelist)
    if (text) out.push(`${label} ${text}`.trim())
    if (template) {
      const code = await readByTemplate(line, engine, template, run.map((w) => w.text).join(''))
      if (code) out.push(code)
    }
  }
  return out
}

const compact = (s: string) => s.replace(/[^A-Za-z0-9]/g, '')

/**
 * For codes with a fixed layout: reads the line once as letters and once as digits, then takes each
 * character from the reading its position calls for. That settles Q/0, J/1 and S/5 from the picture.
 */
async function readByTemplate(line: GrayImage, engine: OcrEngine, template: string, seen: string): Promise<string | undefined> {
  if (Math.abs(compact(seen).length - template.length) > 1) return undefined
  const letters = compact(await engine.readLine(line, 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'))
  const digits = compact(await engine.readLine(line, '0123456789'))
  if (letters.length !== template.length || digits.length !== template.length) return undefined
  return [...template].map((kind, i) => (kind === 'A' ? letters[i] : digits[i])).join('')
}
