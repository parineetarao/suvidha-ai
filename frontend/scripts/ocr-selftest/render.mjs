/** Draws synthetic documents and damages them the way phone photos are damaged. */
import { createCanvas, loadImage } from '@napi-rs/canvas'

/** Small seeded generator, so every run draws the same images. */
export function seededRandom(seed) {
  let a = seed >>> 0
  const next = () => {
    a = (a + 0x6d2b79f5) >>> 0
    let t = Math.imul(a ^ (a >>> 15), 1 | a)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
  return {
    next,
    between: (lo, hi) => lo + next() * (hi - lo),
    int: (lo, hi) => Math.floor(lo + next() * (hi - lo + 1)),
    pick: (list) => list[Math.floor(next() * list.length)],
    digits: (n) => Array.from({ length: n }, () => Math.floor(next() * 10)).join(''),
    letters: (n) => Array.from({ length: n }, () => String.fromCharCode(65 + Math.floor(next() * 26))).join(''),
  }
}

// Windows fonts first, then common Linux and macOS ones. Devanagari falls back to the second list.
const LATIN_FONTS = ['Arial', 'Verdana', 'Tahoma', 'Calibri', 'Times New Roman', 'Georgia']
const DEVANAGARI = '"Nirmala UI", "Noto Sans Devanagari", "Kohinoor Devanagari", sans-serif'
const TINTS = ['#ffffff', '#fdf6e8', '#eef6fb', '#f3faf0', '#fbeff2']

/**
 * `doc.lines` is a list of [text, size, options]. Sizes are for a card 1000 px wide.
 * Every image carries a SPECIMEN footer, so a saved file can never pass for a real document.
 */
export function drawDocument(doc, rnd) {
  const width = 1000
  const gap = rnd.between(1.45, 1.7)
  const height = Math.round(Math.max(doc.page ? 1000 : 630, 130 + doc.lines.reduce((h, [, size]) => h + size * gap, 0)))
  const canvas = createCanvas(width, height)
  const ctx = canvas.getContext('2d')
  ctx.fillStyle = rnd.pick(TINTS)
  ctx.fillRect(0, 0, width, height)
  // Faint wavy lines, like the security print on cards.
  ctx.strokeStyle = 'rgba(120,140,170,0.18)'
  for (let y = 0; y < height; y += 14) {
    ctx.beginPath()
    for (let x = 0; x <= width; x += 20) ctx.lineTo(x, y + Math.sin(x / 60 + y) * 5)
    ctx.stroke()
  }
  if (!doc.page) {
    ctx.fillStyle = '#b9c2cc' // photo placeholder
    ctx.fillRect(width - 250, 170, 200, 250)
  }
  const font = `"${rnd.pick(LATIN_FONTS)}", ${DEVANAGARI}`
  let y = 40
  for (const [text, size, { bold = false, center = false } = {}] of doc.lines) {
    y += size * gap
    ctx.fillStyle = rnd.pick(['#111111', '#1b2433', '#2a2a2a'])
    ctx.font = `${bold ? 'bold ' : ''}${size}px ${font}`
    ctx.textAlign = center ? 'center' : 'left'
    ctx.fillText(text, center ? width / 2 : 45, y)
  }
  ctx.textAlign = 'left'
  ctx.fillStyle = '#7a7a7a'
  ctx.font = '13px Arial'
  ctx.fillText('SPECIMEN', 45, height - 12)
  return canvas
}

/** The damage applied to image number `i`. Every kind appears equally often. */
export const DAMAGE = ['skew', 'blur', 'noise', 'lowres', 'shadow', 'glare', 'cropped', 'turned', 'mixed']

function transform(src, { angle = 0, scale = 1, margin = 60 }) {
  const rad = (angle * Math.PI) / 180
  const w = src.width * scale
  const h = src.height * scale
  const width = Math.round(Math.abs(w * Math.cos(rad)) + Math.abs(h * Math.sin(rad)) + margin * 2)
  const height = Math.round(Math.abs(w * Math.sin(rad)) + Math.abs(h * Math.cos(rad)) + margin * 2)
  const out = createCanvas(width, height)
  const ctx = out.getContext('2d')
  ctx.fillStyle = '#6b5a48' // table top
  ctx.fillRect(0, 0, width, height)
  ctx.translate(width / 2, height / 2)
  ctx.rotate(rad)
  ctx.imageSmoothingQuality = 'high'
  ctx.drawImage(src, -w / 2, -h / 2, w, h)
  return out
}

function blur(src, radius) {
  const out = createCanvas(src.width, src.height)
  const ctx = out.getContext('2d')
  ctx.filter = `blur(${radius}px)`
  ctx.drawImage(src, 0, 0)
  return out
}

function noise(canvas, rnd, amount) {
  const ctx = canvas.getContext('2d')
  const img = ctx.getImageData(0, 0, canvas.width, canvas.height)
  for (let i = 0; i < img.data.length; i += 4) {
    const n = (rnd.next() + rnd.next() - 1) * amount
    for (let c = 0; c < 3; c++) img.data[i + c] += n
  }
  ctx.putImageData(img, 0, 0)
  return canvas
}

function shadow(canvas, rnd) {
  const ctx = canvas.getContext('2d')
  const g = ctx.createLinearGradient(0, 0, canvas.width, canvas.height * rnd.next())
  g.addColorStop(0, `rgba(0,0,0,${rnd.between(0.45, 0.65)})`)
  g.addColorStop(1, 'rgba(0,0,0,0)')
  ctx.fillStyle = g
  ctx.fillRect(0, 0, canvas.width, canvas.height)
  return canvas
}

/** A lamp reflected in the plastic: a white patch that fades out, over a random part of the text. */
function glare(canvas, rnd) {
  const ctx = canvas.getContext('2d')
  const x = canvas.width * rnd.between(0.15, 0.85)
  const y = canvas.height * rnd.between(0.15, 0.7)
  const g = ctx.createRadialGradient(x, y, 20, x, y, rnd.between(110, 190))
  g.addColorStop(0, 'rgba(255,255,255,1)')
  g.addColorStop(0.45, 'rgba(255,255,255,0.92)')
  g.addColorStop(1, 'rgba(255,255,255,0)')
  ctx.fillStyle = 'rgba(60,60,60,0.25)' // the rest of the photo is darker
  ctx.fillRect(0, 0, canvas.width, canvas.height)
  ctx.fillStyle = g
  ctx.fillRect(0, 0, canvas.width, canvas.height)
  return canvas
}

/** The top of the document, often its title, is outside the photo. */
function cropTop(src, rnd) {
  const cut = Math.round(src.height * rnd.between(0.08, 0.2))
  const out = createCanvas(src.width, src.height - cut)
  out.getContext('2d').drawImage(src, 0, -cut)
  return out
}

export async function degrade(canvas, kind, rnd) {
  const sign = rnd.pick([-1, 1])
  let out = canvas
  if (kind === 'skew') out = transform(out, { angle: sign * rnd.between(2, 6) })
  if (kind === 'blur') out = blur(out, rnd.between(1.2, 2.8))
  if (kind === 'noise') out = noise(out, rnd, rnd.between(60, 110))
  if (kind === 'lowres') out = transform(out, { scale: rnd.between(0.36, 0.55), margin: 10 })
  if (kind === 'shadow') out = shadow(out, rnd)
  if (kind === 'glare') out = glare(out, rnd)
  if (kind === 'cropped') out = cropTop(out, rnd)
  if (kind === 'turned') out = transform(out, { angle: rnd.pick([90, 180, 270]) + sign * rnd.between(0, 1.5) })
  if (kind === 'mixed') out = noise(shadow(blur(transform(out, { angle: sign * rnd.between(1, 3) }), rnd.between(0.6, 1.1)), rnd), rnd, 40)
  // Phone photos arrive as JPEG.
  return loadImage(await out.encode('jpeg', Math.round(rnd.between(55, 80))))
}
