/**
 * Copies the OCR and PDF runtime files from node_modules into public/, so the browser never
 * needs a CDN and document checks work offline. Runs before `npm run dev` and `npm run build`.
 * The files always match the installed package versions, so they are git-ignored.
 */
import { copyFileSync, existsSync, mkdirSync, readdirSync, statSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = join(dirname(fileURLToPath(import.meta.url)), '..')
const from = (...p) => join(root, 'node_modules', ...p)
const to = (...p) => join(root, 'public', ...p)

const files = [
  [from('tesseract.js', 'dist', 'worker.min.js'), to('tesseract', 'worker.min.js')],
  // The worker picks one of these three by CPU support (plain, SIMD, relaxed SIMD).
  ...['lstm', 'simd-lstm', 'relaxedsimd-lstm'].map((v) => [
    from('tesseract.js-core', `tesseract-core-${v}.wasm.js`),
    to('tesseract', 'core', `tesseract-core-${v}.wasm.js`),
  ]),
  ...['eng', 'hin', 'mar'].map((l) => [
    from('@tesseract.js-data', l, '4.0.0_best_int', `${l}.traineddata.gz`),
    to('tesseract', 'lang', `${l}.traineddata.gz`),
  ]),
  // The legacy build supports older phones' browsers.
  [from('pdfjs-dist', 'legacy', 'build', 'pdf.worker.min.mjs'), to('pdfjs', 'pdf.worker.min.mjs')],
]
for (const dir of ['cmaps', 'standard_fonts', 'wasm']) {
  for (const name of readdirSync(from('pdfjs-dist', dir))) {
    files.push([from('pdfjs-dist', dir, name), to('pdfjs', dir, name)])
  }
}

let copied = 0
for (const [src, dest] of files) {
  if (!existsSync(src)) {
    console.error(`Missing ${src}\nRun "npm install" in frontend/ first.`)
    process.exit(1)
  }
  if (existsSync(dest) && statSync(dest).size === statSync(src).size && statSync(dest).mtimeMs >= statSync(src).mtimeMs) continue
  mkdirSync(dirname(dest), { recursive: true })
  copyFileSync(src, dest)
  copied++
}
console.log(`OCR assets ready in public/ (${copied} copied, ${files.length - copied} up to date)`)
