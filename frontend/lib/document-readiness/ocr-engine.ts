import type { Worker, WorkerOptions } from 'tesseract.js'
import { encodePgm, type GrayImage, type Rect } from './image-ops'

export interface OcrWord {
  text: string
  confidence: number
  box: Rect
}

export interface OcrPage {
  text: string
  confidence: number
  lines: OcrWord[][]
}

/** The two readings the pipeline needs. The browser and the Node benchmark both use createOcrEngine. */
export interface OcrEngine {
  /** Reads a whole page. "all" is English, Hindi and Marathi; "eng" is faster and better at digits. */
  readPage(img: GrayImage, langs: 'all' | 'eng'): Promise<OcrPage>
  /** Reads one line, limited to the given characters. */
  readLine(img: GrayImage, whitelist: string): Promise<string>
  terminate(): Promise<void>
}

type CreateWorker = (langs: string, oem: number, options: Partial<WorkerOptions>) => Promise<Worker>

const PSM_AUTO = '3'
const PSM_SINGLE_LINE = '7'
const LSTM_ONLY = 1

export function createOcrEngine(createWorker: CreateWorker, options: Partial<WorkerOptions>): OcrEngine {
  const workers: { all?: Promise<Worker>; eng?: Promise<Worker> } = {}
  const worker = (langs: 'all' | 'eng') =>
    (workers[langs] ??= createWorker(langs === 'all' ? 'eng+hin+mar' : 'eng', LSTM_ONLY, options).catch((err) => {
      workers[langs] = undefined // let a retry start again
      throw err
    }))
  const toInput = (img: GrayImage) => {
    const bytes = encodePgm(img)
    // tesseract.js takes a Blob in the browser and a Buffer in Node.
    return typeof window === 'undefined' ? Buffer.from(bytes) : new Blob([bytes])
  }
  // Tesseract accepts its own variables next to the tesseract.js options, but the types omit them.
  const vars = (v: Record<string, string>) => ({ user_defined_dpi: '300', ...v }) as object

  return {
    async readPage(img, langs) {
      const w = await worker(langs)
      const { data } = await w.recognize(toInput(img), vars({ tessedit_pageseg_mode: PSM_AUTO }), { text: true, blocks: true })
      const lines = (data.blocks ?? []).flatMap((b) =>
        b.paragraphs.flatMap((p) =>
          p.lines.map((l) =>
            l.words.map((word) => ({
              text: word.text,
              confidence: word.confidence,
              box: { left: word.bbox.x0, top: word.bbox.y0, width: word.bbox.x1 - word.bbox.x0, height: word.bbox.y1 - word.bbox.y0 },
            })),
          ),
        ),
      )
      return { text: data.text ?? '', confidence: data.confidence ?? 0, lines }
    },
    async readLine(img, whitelist) {
      const w = await worker('eng')
      const { data } = await w.recognize(toInput(img), vars({ tessedit_pageseg_mode: PSM_SINGLE_LINE, tessedit_char_whitelist: whitelist }))
      return (data.text ?? '').replace(/\s+/g, ' ').trim()
    },
    async terminate() {
      const all = Object.values(workers)
      workers.all = workers.eng = undefined
      await Promise.allSettled(all.map(async (w) => (await w)?.terminate()))
    },
  }
}
