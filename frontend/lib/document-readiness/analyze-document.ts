/**
 * The one entry point for checking an uploaded document in the browser. Every upload path calls
 * analyzeDocument; nothing else in the app talks to Tesseract or PDF.js.
 *
 * Privacy: the file is decoded and read on the device. All workers, models and fonts come from this
 * site's own /tesseract and /pdfjs folders (see scripts/setup-ocr-assets.mjs), never from a CDN.
 */
import { analyzeImage, type SourceImage } from './analyze-image'
import type { ProfileForCheck } from './analyze-text'
import { targetSize, toGray } from './image-ops'
import { createOcrEngine, type OcrEngine } from './ocr-engine'
import type { DocumentReadinessResult, DocumentType, OCRStageUpdate } from './types'

export type DocumentErrorCode =
  | 'invalidFileType'
  | 'fileTooLarge'
  | 'unreadableFile'
  | 'pdfPasswordNeeded'
  | 'pdfPasswordWrong'
  | 'workerLoadFailed'
  | 'ocrFailed'

export class DocumentError extends Error {
  constructor(readonly code: DocumentErrorCode) {
    super(code)
  }
}

export const IMAGE_ACCEPT = 'image/jpeg,image/png,image/webp'
export const FILE_ACCEPT = `${IMAGE_ACCEPT},application/pdf`
const MAX_FILE_BYTES = 10 * 1024 * 1024

export function isPdf(file: File): boolean {
  return file.type === 'application/pdf' || (!file.type && /\.pdf$/i.test(file.name))
}

/** The reason a file cannot be checked, or undefined when it can. */
export function fileProblem(file: File): 'invalidFileType' | 'fileTooLarge' | undefined {
  if (!isPdf(file) && !IMAGE_ACCEPT.split(',').includes(file.type)) return 'invalidFileType'
  if (file.size > MAX_FILE_BYTES) return 'fileTooLarge'
  return undefined
}

export interface AnalyzeOptions {
  onStage?: (update: OCRStageUpdate) => void
  /** For a protected PDF such as an e-Aadhaar. Used once, on the device, and not kept. */
  pdfPassword?: string
}

/** Checks one document. Throws only DocumentError. */
export async function analyzeDocument(
  file: File,
  expectedType: DocumentType,
  profile?: ProfileForCheck,
  { onStage = () => {}, pdfPassword }: AnalyzeOptions = {},
): Promise<DocumentReadinessResult> {
  const problem = fileProblem(file)
  if (problem) throw new DocumentError(problem)
  onStage({ stageKey: 'preparing_image', progress: 5 })
  const source = isPdf(file) ? await decodePdf(file, pdfPassword) : await decodeImage(file)
  return withEngine(onStage, (engine, report) => analyzeImage(source, engine, expectedType, profile, report))
}

// --- Decoding ----------------------------------------------------------------------------------

function readPixels(width: number, height: number, draw: (ctx: CanvasRenderingContext2D) => void): SourceImage['gray'] {
  const canvas = document.createElement('canvas')
  canvas.width = width
  canvas.height = height
  const ctx = canvas.getContext('2d', { willReadFrequently: true })
  if (!ctx) throw new DocumentError('unreadableFile')
  ctx.fillStyle = '#fff' // transparent PNGs would otherwise turn black
  ctx.fillRect(0, 0, width, height)
  draw(ctx)
  const gray = toGray(ctx.getImageData(0, 0, width, height).data, width, height)
  canvas.width = canvas.height = 0 // frees the pixels at once on phones
  return gray
}

async function decodeImage(file: File): Promise<SourceImage> {
  let bitmap: ImageBitmap
  try {
    bitmap = await createImageBitmap(file, { imageOrientation: 'from-image' }) // honours EXIF
  } catch {
    throw new DocumentError('unreadableFile')
  }
  const original = { width: bitmap.width, height: bitmap.height }
  const { width, height } = targetSize(original.width, original.height)
  try {
    const gray = readPixels(width, height, (ctx) => {
      ctx.imageSmoothingQuality = 'high'
      ctx.drawImage(bitmap, 0, 0, width, height)
    })
    return { gray, original }
  } finally {
    bitmap.close()
  }
}

/** Renders page 1, which holds the details on every document we know. */
async function decodePdf(file: File, password?: string): Promise<SourceImage> {
  const pdfjs = await import('pdfjs-dist/legacy/build/pdf.mjs').catch(() => {
    throw new DocumentError('workerLoadFailed')
  })
  pdfjs.GlobalWorkerOptions.workerSrc = '/pdfjs/pdf.worker.min.mjs'
  const task = pdfjs.getDocument({
    data: new Uint8Array(await file.arrayBuffer()),
    password,
    cMapUrl: '/pdfjs/cmaps/',
    standardFontDataUrl: '/pdfjs/standard_fonts/',
    wasmUrl: '/pdfjs/wasm/',
    verbosity: pdfjs.VerbosityLevel.ERRORS,
  })
  try {
    const page = await (await task.promise).getPage(1)
    const base = page.getViewport({ scale: 1 })
    const long = Math.max(base.width, base.height)
    const scale = targetSize(1000, 1000).width / long
    const viewport = page.getViewport({ scale })
    const canvas = document.createElement('canvas')
    canvas.width = Math.ceil(viewport.width)
    canvas.height = Math.ceil(viewport.height)
    await page.render({ canvas, viewport }).promise
    const gray = readPixels(canvas.width, canvas.height, (ctx) => ctx.drawImage(canvas, 0, 0))
    return { gray, original: { width: gray.width, height: gray.height } }
  } catch (err) {
    if (err instanceof Error && err.name === 'PasswordException') {
      throw new DocumentError(password ? 'pdfPasswordWrong' : 'pdfPasswordNeeded')
    }
    throw new DocumentError('unreadableFile')
  } finally {
    void task.destroy()
  }
}

// --- Engine ------------------------------------------------------------------------------------

/** Loading the models takes seconds and over 100 MB, so keep them between checks, but not for long. */
const IDLE_MS = 90_000

let engine: OcrEngine | undefined
let idleTimer: ReturnType<typeof setTimeout> | undefined
let queue: Promise<unknown> = Promise.resolve()
let onLog: (message: { status: string; progress: number }) => void = () => {}

async function getEngine(): Promise<OcrEngine> {
  if (engine) return engine
  const { createWorker } = await import('tesseract.js')
  const base = `${window.location.origin}/tesseract`
  engine = createOcrEngine(createWorker, {
    workerPath: `${base}/worker.min.js`,
    corePath: `${base}/core`,
    langPath: `${base}/lang`,
    cachePath: 'suvidha-ocr', // not the default key, which may hold other models from a CDN
    workerBlobURL: false,
    logger: (m) => onLog(m),
    errorHandler: () => {}, // failures arrive as rejected promises; the default also throws globally
  })
  return engine
}

function withEngine<T>(
  onStage: (update: OCRStageUpdate) => void,
  run: (engine: OcrEngine, report: (update: OCRStageUpdate) => void) => Promise<T>,
): Promise<T> {
  const job = queue.then(async () => {
    clearTimeout(idleTimer)
    let loaded = false
    let last = 5
    const report = (update: OCRStageUpdate) => {
      last = Math.max(last, Math.round(update.progress))
      onStage({ ...update, progress: last })
    }
    onLog = ({ status, progress }) => {
      if (status === 'recognizing text') {
        loaded = true
        report({ stageKey: 'reading_document', progress: 35 + progress * 25 })
      } else if (!loaded) {
        report({ stageKey: 'loading_language_model', progress: 10 + progress * 20 })
      }
    }
    try {
      return await run(await getEngine(), report)
    } catch {
      // A crashed worker stays broken, so the next try starts a new one. The cause is not logged:
      // it could contain document text.
      const broken = engine
      engine = undefined
      void broken?.terminate()
      throw new DocumentError(loaded ? 'ocrFailed' : 'workerLoadFailed')
    } finally {
      onLog = () => {}
      idleTimer = setTimeout(() => {
        void engine?.terminate()
        engine = undefined
      }, IDLE_MS)
    }
  })
  queue = job.catch(() => {})
  return job
}
