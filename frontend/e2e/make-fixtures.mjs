/**
 * Draws the synthetic documents the end-to-end tests upload, with the same builders and renderer as
 * the OCR self-test. Every image is invented and carries a SPECIMEN mark. Run through tsx:
 *
 *   npx tsx e2e/make-fixtures.mjs <output folder>
 *
 * Writes one clean JPEG per document type and manifest.json with what each one says (the full ID
 * number, name, fields and every printed line), so the privacy test knows what must never leave
 * the browser.
 */
import { createCanvas } from '@napi-rs/canvas'
import { mkdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { makeBuilders } from '../scripts/ocr-selftest/documents.mjs'
import { drawDocument, seededRandom } from '../scripts/ocr-selftest/render.mjs'

const V = await import('../lib/document-readiness/validators.ts')
const out = process.argv[2]
if (!out) throw new Error('usage: tsx e2e/make-fixtures.mjs <output folder>')
mkdirSync(out, { recursive: true })

const TYPES = [
  'aadhaar', 'pan_card', 'voter_id', 'bank_passbook', 'income_certificate', 'caste_certificate', 'domicile_certificate', 'ration_card',
  'land_record', 'disability_certificate', 'birth_certificate', 'marksheet', 'eshram_card', 'job_card',
]
const builders = makeBuilders(V)

/** Every document belongs to the same invented person, "Test User". */
function onePerson(rnd) {
  return { ...rnd, pick: (list) => (list.includes('Test') ? 'Test' : list.includes('User') ? 'User' : rnd.pick(list)) }
}

const manifest = {}
for (const type of TYPES) {
  // The builders vary language and layout by chance; take the first English variant with a readable name.
  let doc
  let rnd
  for (let seed = 1; seed < 200; seed++) {
    rnd = onePerson(seededRandom(8000 + TYPES.indexOf(type) * 211 + seed))
    doc = builders[type](rnd)
    const latin = doc.lines.every(([text]) => !/[ऀ-ॿ]/.test(text) || /[A-Za-z]/.test(text))
    if (latin && (doc.name || type === 'ration_card' || type === 'job_card')) break
  }
  const image = drawDocument(doc, rnd)
  const canvas = createCanvas(image.width, image.height)
  canvas.getContext('2d').drawImage(image, 0, 0)
  const file = `${type}.jpg`
  writeFileSync(join(out, file), await canvas.encode('jpeg', 90))
  manifest[type] = { file, id: doc.id ?? null, name: doc.name ?? null, fields: doc.fields ?? {}, lines: doc.lines.map(([text]) => text) }
}
writeFileSync(join(out, 'manifest.json'), JSON.stringify(manifest, null, 2))
console.log(`wrote ${TYPES.length} synthetic documents to ${out}`)
