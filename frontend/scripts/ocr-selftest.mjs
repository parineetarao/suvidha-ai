/**
 * Measures the document pipeline on synthetic images. Runs the same TypeScript code as the
 * browser (lib/document-readiness), with tesseract.js in Node and language data from node_modules.
 *
 *   npm run ocr:selftest                              30 images per type, half clean, half damaged
 *   npm run ocr:selftest -- --count 10 --types pan_card,aadhaar
 *   npm run ocr:selftest -- --seed 99                 other images: use it to check for overfitting
 *   npm run ocr:selftest -- --save DIR                also write the images, to look at them
 *   npm run ocr:selftest -- --misses                  print the raw text of failures (synthetic data only)
 *   npm run ocr:selftest -- --json FILE               write the numbers
 */
import { createCanvas } from '@napi-rs/canvas'
import { copyFileSync, mkdirSync, mkdtempSync, writeFileSync } from 'node:fs'
import { availableParallelism, tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { parseArgs } from 'node:util'
import { createWorker } from 'tesseract.js'
import { makeBuilders } from './ocr-selftest/documents.mjs'
import { DAMAGE, degrade, drawDocument, seededRandom } from './ocr-selftest/render.mjs'

const lib = (name) => import(`../lib/document-readiness/${name}.ts`)
const { targetSize, toGray } = await lib('image-ops')
const { createOcrEngine } = await lib('ocr-engine')
const { readDocument } = await lib('analyze-image')
const { analyzeText } = await lib('analyze-text')
const V = await lib('validators')

const { values: args } = parseArgs({
  options: {
    count: { type: 'string', default: '30' }, seed: { type: 'string', default: '7' }, types: { type: 'string' },
    save: { type: 'string' }, json: { type: 'string' }, misses: { type: 'boolean', default: false },
  },
})

const builders = makeBuilders(V)
const ALL_TYPES = Object.keys(builders)
const types = args.types ? args.types.split(',') : ALL_TYPES
const count = +args.count

/** Full number from the raw text, so a right "last four" with wrong earlier digits counts as a miss. */
const FULL_ID = {
  aadhaar: (t) => V.findAadhaar(t)?.digits, pan_card: (t) => V.findPan(t)?.value, voter_id: (t) => V.findVoterId(t)?.value,
  driving_licence: (t) => V.findDrivingLicence(t)?.value, passport: (t) => V.findPassport(t)?.value, bank_passbook: V.findAccountNumber,
  ration_card: V.findRationCardNumber, disability_certificate: (t) => V.findUdid(t)?.value, eshram_card: V.findEshramUan,
  job_card: V.findJobCard, udyam_registration: V.findUdyam,
}

// One folder with the three language files, as tesseract.js expects. Nothing is downloaded.
const root = join(dirname(fileURLToPath(import.meta.url)), '..')
const langPath = mkdtempSync(join(tmpdir(), 'ocr-selftest-'))
for (const l of ['eng', 'hin', 'mar']) {
  copyFileSync(join(root, 'node_modules', '@tesseract.js-data', l, '4.0.0_best_int', `${l}.traineddata.gz`), join(langPath, `${l}.traineddata.gz`))
}

/** Same decoding step as the browser: draw at the OCR size, then go to grayscale. */
function toSource(image) {
  const size = targetSize(image.width, image.height)
  const canvas = createCanvas(size.width, size.height)
  const ctx = canvas.getContext('2d')
  ctx.imageSmoothingQuality = 'high'
  ctx.drawImage(image, 0, 0, size.width, size.height)
  const { data } = ctx.getImageData(0, 0, size.width, size.height)
  return { gray: toGray(data, size.width, size.height), original: { width: image.width, height: image.height } }
}

const jobs = types.flatMap((type) => Array.from({ length: count }, (_, i) => ({ type, i })))
const records = []

async function run(engine, { type, i }) {
  const rnd = seededRandom(+args.seed * 100003 + ALL_TYPES.indexOf(type) * 1009 + i)
  const doc = builders[type](rnd)
  const kind = i % 2 === 0 ? 'clean' : DAMAGE[((i - 1) / 2) % DAMAGE.length]
  let image = drawDocument(doc, rnd)
  if (kind !== 'clean') image = await degrade(image, kind, rnd)
  if (args.save) {
    const out = createCanvas(image.width, image.height)
    out.getContext('2d').drawImage(image, 0, 0)
    mkdirSync(args.save, { recursive: true })
    writeFileSync(join(args.save, `${type}-${String(i).padStart(2, '0')}-${kind}.jpg`), await out.encode('jpeg', 85))
  }
  const started = performance.now()
  const { result, rawText } = await readDocument(toSource(image), engine, type, doc.name ? { name: doc.name } : undefined)
  const seconds = (performance.now() - started) / 1000

  const same = (a, b) => (a ?? '').toUpperCase() === (b ?? '').toUpperCase()
  const fields = Object.fromEntries(Object.entries(doc.fields ?? {}).map(([k, v]) => [k, same(result.fields[k]?.value, v)]))
  if (doc.name) fields.name = same(result.extractedName, doc.name)
  // The same reading, offered for every other type: how often is the user told it is the wrong one?
  const others = ALL_TYPES.filter((t) => t !== type)
  const caught = others.filter((t) => analyzeText({ text: rawText, documentType: t }).typeMatch === 'mismatch').length
  const record = {
    type, i, kind, seconds, quality: result.quality, score: result.score, fields,
    id: doc.id ? FULL_ID[type](rawText) === doc.id : undefined,
    // A number that passed its checks but is not the printed one.
    wrongId: !!doc.id && (result.level === 'valid' || result.level === 'format_only') && !!FULL_ID[type](rawText) && FULL_ID[type](rawText) !== doc.id,
    right: result.typeMatch === 'match', falseAlarm: result.typeMatch === 'mismatch', caught: caught / others.length,
  }
  records.push(record)
  if (args.misses && (record.id === false || !record.right || Object.values(fields).includes(false) || caught < others.length)) {
    console.log(`\n--- ${type} #${i} ${kind} id=${record.id} match=${result.typeMatch}/${result.detectedType} caught=${caught}/${others.length}`)
    console.log('truth', doc.id, JSON.stringify(doc.fields), doc.name, '| fields', JSON.stringify(Object.fromEntries(Object.entries(result.fields).map(([k, f]) => [k, f.value]))))
    console.log(rawText.replace(/\n+/g, '\n'))
  }
}

const queue = [...jobs]
const lanes = Math.max(1, Math.min(8, Math.floor(availableParallelism() / 2)))
await Promise.all(
  Array.from({ length: lanes }, async () => {
    const engine = createOcrEngine(createWorker, { langPath, cacheMethod: 'none' })
    for (let job = queue.shift(); job; job = queue.shift()) await run(engine, job)
    await engine.terminate()
  }),
)

const rate = (list, get) => {
  const values = list.map(get).filter((v) => v !== undefined)
  return values.length ? values.reduce((a, b) => a + Number(b), 0) / values.length : undefined
}
const pct = (v) => (v === undefined ? '-' : `${Math.round(v * 100)}%`)
const summary = (list) => {
  const clean = list.filter((r) => r.kind === 'clean')
  const damaged = list.filter((r) => r.kind !== 'clean')
  const fieldRate = (l) => rate(l.flatMap((r) => Object.values(r.fields)), (v) => v)
  return {
    images: list.length, idClean: rate(clean, (r) => r.id), idDamaged: rate(damaged, (r) => r.id), wrongId: list.filter((r) => r.wrongId).length,
    fieldsClean: fieldRate(clean), fieldsDamaged: fieldRate(damaged),
    typeClean: rate(clean, (r) => r.right), typeDamaged: rate(damaged, (r) => r.right), falseAlarm: rate(list, (r) => r.falseAlarm),
    wrongDocClean: rate(clean, (r) => r.caught), wrongDocDamaged: rate(damaged, (r) => r.caught), seconds: rate(list, (r) => r.seconds),
  }
}
const rows = [...types.map((t) => [t, summary(records.filter((r) => r.type === t))]), ['ALL', summary(records)]]

console.log(`\nSynthetic images only. seed ${args.seed}, ${count} per type. "c" clean, "d" damaged.\n`)
console.log('| type | ID c | ID d | accepted wrong ID | fields c | fields d | type c | type d | false alarm | wrong doc caught c | d | s/image |')
console.log('|---|---|---|---|---|---|---|---|---|---|---|---|')
for (const [name, s] of rows) {
  console.log(`| ${[name, pct(s.idClean), pct(s.idDamaged), s.wrongId, pct(s.fieldsClean), pct(s.fieldsDamaged), pct(s.typeClean), pct(s.typeDamaged), pct(s.falseAlarm), pct(s.wrongDocClean), pct(s.wrongDocDamaged), s.seconds.toFixed(1)].join(' | ')} |`)
}
console.log('\n| damage | images | ID | fields | type | wrong doc caught | quality tips |')
console.log('|---|---|---|---|---|---|---|')
for (const kind of ['clean', ...DAMAGE]) {
  const list = records.filter((r) => r.kind === kind)
  if (!list.length) continue
  const tips = {}
  for (const q of list.flatMap((r) => r.quality)) tips[q] = (tips[q] ?? 0) + 1
  console.log(`| ${[kind, list.length, pct(rate(list, (r) => r.id)), pct(rate(list.flatMap((r) => Object.values(r.fields)), (v) => v)), pct(rate(list, (r) => r.right)), pct(rate(list, (r) => r.caught)), Object.entries(tips).map(([k, n]) => `${k} ${n}`).join(', ') || '-'].join(' | ')} |`)
}
if (args.json) writeFileSync(args.json, JSON.stringify({ seed: +args.seed, count, types: Object.fromEntries(rows) }, null, 2))
process.exit(0)
