/**
 * Pure pixel operations on 8-bit grayscale images. No canvas, no DOM: the browser pipeline and
 * scripts/ocr-selftest.mjs run exactly this code.
 */

export interface GrayImage {
  width: number
  height: number
  data: Uint8ClampedArray
}

export interface Rect {
  left: number
  top: number
  width: number
  height: number
}

/** Tesseract reads best when the long side of a card or page is about this many pixels. */
export const TARGET_LONG_SIDE = 2000
const MAX_UPSCALE = 3

/** Size to draw a source image at before OCR: large photos shrink, small crops grow. */
export function targetSize(width: number, height: number): { width: number; height: number } {
  const scale = Math.min(MAX_UPSCALE, TARGET_LONG_SIDE / Math.max(width, height))
  return { width: Math.max(1, Math.round(width * scale)), height: Math.max(1, Math.round(height * scale)) }
}

export function toGray(rgba: Uint8ClampedArray | Uint8Array, width: number, height: number): GrayImage {
  const data = new Uint8ClampedArray(width * height)
  for (let i = 0, p = 0; p < data.length; i += 4, p++) {
    data[p] = 0.299 * rgba[i] + 0.587 * rgba[i + 1] + 0.114 * rgba[i + 2]
  }
  return { width, height, data }
}

/** Stretches contrast between the 1st and 99th percentile, ignoring stray dark or bright pixels. */
export function stretchContrast(img: GrayImage): GrayImage {
  const histogram = new Uint32Array(256)
  for (const v of img.data) histogram[v]++
  const cut = img.data.length * 0.01
  let lo = 0
  for (let acc = 0; lo < 255 && (acc += histogram[lo]) < cut; ) lo++
  let hi = 255
  for (let acc = 0; hi > 0 && (acc += histogram[hi]) < cut; ) hi--
  const range = Math.max(1, hi - lo)
  const data = new Uint8ClampedArray(img.data.length)
  for (let i = 0; i < data.length; i++) data[i] = ((img.data[i] - lo) * 255) / range
  return { ...img, data }
}

/** Summed-area table with one row and column of zeros, so any window mean costs four lookups. */
function integralImage(img: GrayImage): Float64Array {
  const { width: w, height: h, data } = img
  const sum = new Float64Array((w + 1) * (h + 1))
  for (let y = 0; y < h; y++) {
    let row = 0
    for (let x = 0; x < w; x++) {
      row += data[y * w + x]
      sum[(y + 1) * (w + 1) + x + 1] = sum[y * (w + 1) + x + 1] + row
    }
  }
  return sum
}

/** Mean of the square window around each pixel. */
function localMean(img: GrayImage, radius: number): Float32Array {
  const { width: w, height: h } = img
  const sum = integralImage(img)
  const out = new Float32Array(w * h)
  for (let y = 0; y < h; y++) {
    const y0 = Math.max(0, y - radius)
    const y1 = Math.min(h, y + radius + 1)
    for (let x = 0; x < w; x++) {
      const x0 = Math.max(0, x - radius)
      const x1 = Math.min(w, x + radius + 1)
      const total = sum[y1 * (w + 1) + x1] - sum[y0 * (w + 1) + x1] - sum[y1 * (w + 1) + x0] + sum[y0 * (w + 1) + x0]
      out[y * w + x] = total / ((x1 - x0) * (y1 - y0))
    }
  }
  return out
}

/**
 * Compares each pixel with the mean of its neighbourhood instead of one global value, which
 * keeps text readable across shadows, glare and the patterned backgrounds of ID cards.
 */
export function adaptiveThreshold(img: GrayImage, ratio = 0.85): GrayImage {
  const mean = localMean(img, Math.max(8, Math.round(Math.max(img.width, img.height) / 80)))
  return { ...img, data: img.data.map((v, i) => (v < mean[i] * ratio ? 0 : 255)) }
}

/** Evens out shadows: divides by the brightness of the surrounding paper, keeping soft letter edges. */
export function flattenBackground(img: GrayImage): GrayImage {
  const mean = localMean(img, Math.max(12, Math.round(Math.max(img.width, img.height) / 40)))
  return { ...img, data: img.data.map((v, i) => (v / Math.max(20, mean[i])) * 215) }
}

/** Typical grain between neighbouring pixels. The median ignores letters and edges. */
export function noiseLevel({ width: w, height: h, data }: GrayImage): number {
  const histogram = new Uint32Array(1024)
  let count = 0
  for (let y = 2; y < h - 2; y += 3) {
    for (let x = 2; x < w - 2; x += 3) {
      const i = y * w + x
      // Two pixels apart, so that grain which was enlarged along with the photo still counts.
      histogram[Math.abs(4 * data[i] - data[i - 2] - data[i + 2] - data[i - 2 * w] - data[i + 2 * w])]++
      count++
    }
  }
  let median = 0
  for (let acc = 0; median < 1023 && (acc += histogram[median]) < count / 2; ) median++
  return median / 4
}

export function denoise(img: GrayImage, radius: number): GrayImage {
  return { ...img, data: Uint8ClampedArray.from(localMean(img, radius)) }
}

const MAX_SKEW = 8

/**
 * Finds the tilt in degrees, clockwise positive, at which rows of text line up best: at the right
 * angle, the count of dark pixels per row changes most sharply between lines and gaps.
 */
export function estimateSkew(img: GrayImage): number {
  const small = adaptiveThreshold(resize(img, Math.min(1, 700 / Math.max(img.width, img.height))))
  const { width: w, height: h, data } = small
  const points: [number, number][] = []
  // The outer edge is usually table, not document.
  const mx = Math.round(w * 0.06)
  const my = Math.round(h * 0.06)
  for (let y = my; y < h - my; y++) for (let x = mx; x < w - mx; x++) if (data[y * w + x] === 0) points.push([x, y])
  if (points.length < 200) return 0

  const sharpness = (degrees: number) => {
    const slope = Math.tan((degrees * Math.PI) / 180)
    const rows = new Float64Array(h + w)
    const offset = Math.round(w / 2)
    for (const [x, y] of points) rows[Math.round(y - x * slope) + offset]++
    let total = 0
    for (let i = 1; i < rows.length; i++) total += (rows[i] - rows[i - 1]) ** 2
    return total
  }
  let best = 0
  let bestValue = sharpness(0) * 1.05 // leave straight images alone
  const consider = (angle: number) => {
    const value = sharpness(angle)
    if (value > bestValue) {
      best = angle
      bestValue = value
    }
  }
  for (let a = -MAX_SKEW; a <= MAX_SKEW; a += 0.5) consider(a)
  const coarse = best
  for (let a = coarse - 0.4; a <= coarse + 0.4; a += 0.1) consider(a)
  return best
}

/** Rotates counter-clockwise by a small angle, which undoes a clockwise tilt. New corners are white. */
export function deskew(img: GrayImage, degrees: number): GrayImage {
  const { width: w, height: h, data: src } = img
  const rad = (degrees * Math.PI) / 180
  const cos = Math.cos(rad)
  const sin = Math.sin(rad)
  const data = new Uint8ClampedArray(w * h).fill(255)
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const dx = x - w / 2
      const dy = y - h / 2
      const sx = dx * cos - dy * sin + w / 2
      const sy = dx * sin + dy * cos + h / 2
      const x0 = Math.floor(sx)
      const y0 = Math.floor(sy)
      if (x0 < 0 || y0 < 0 || x0 >= w - 1 || y0 >= h - 1) continue
      const fx = sx - x0
      const i = y0 * w + x0
      const top = src[i] * (1 - fx) + src[i + 1] * fx
      const bottom = src[i + w] * (1 - fx) + src[i + w + 1] * fx
      data[y * w + x] = top + (bottom - top) * (sy - y0)
    }
  }
  return { width: w, height: h, data }
}

/** Grain above this makes Tesseract see dots as accents and split lines. */
const NOISY = 7

/** Everything done to a photo before the first reading. */
export function prepareForOcr(gray: GrayImage): GrayImage {
  const noise = noiseLevel(gray)
  return stretchContrast(flattenBackground(noise > NOISY ? denoise(gray, noise > NOISY * 2 ? 2 : 1) : gray))
}

export type Rotation = 0 | 90 | 180 | 270

/** Rotates clockwise by a quarter turn multiple. */
export function rotate(img: GrayImage, degrees: Rotation): GrayImage {
  if (degrees === 0) return img
  const { width: w, height: h, data: src } = img
  const data = new Uint8ClampedArray(src.length)
  if (degrees === 180) {
    for (let i = 0; i < src.length; i++) data[src.length - 1 - i] = src[i]
    return { width: w, height: h, data }
  }
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const nx = degrees === 90 ? h - 1 - y : y
      const ny = degrees === 90 ? x : w - 1 - x
      data[ny * h + nx] = src[y * w + x]
    }
  }
  return { width: h, height: w, data }
}

/** Cuts out a rectangle, clamped to the image. */
export function crop(img: GrayImage, rect: Rect): GrayImage {
  const left = Math.max(0, Math.min(img.width - 1, Math.floor(rect.left)))
  const top = Math.max(0, Math.min(img.height - 1, Math.floor(rect.top)))
  const width = Math.max(1, Math.min(img.width - left, Math.ceil(rect.width)))
  const height = Math.max(1, Math.min(img.height - top, Math.ceil(rect.height)))
  const data = new Uint8ClampedArray(width * height)
  for (let y = 0; y < height; y++) {
    const start = (top + y) * img.width + left
    data.set(img.data.subarray(start, start + width), y * width)
  }
  return { width, height, data }
}

/** Bilinear resize. Reductions below half average whole blocks first, so thin strokes survive. */
export function resize(img: GrayImage, scale: number): GrayImage {
  if (scale < 0.5) {
    const k = Math.floor(1 / scale)
    const w = Math.max(1, Math.floor(img.width / k))
    const h = Math.max(1, Math.floor(img.height / k))
    const data = new Uint8ClampedArray(w * h)
    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) {
        let total = 0
        for (let j = 0; j < k; j++) for (let i = 0; i < k; i++) total += img.data[(y * k + j) * img.width + x * k + i]
        data[y * w + x] = total / (k * k)
      }
    }
    return resize({ width: w, height: h, data }, scale * k)
  }
  const w = Math.max(1, Math.round(img.width * scale))
  const h = Math.max(1, Math.round(img.height * scale))
  if (w === img.width && h === img.height) return img
  const data = new Uint8ClampedArray(w * h)
  for (let y = 0; y < h; y++) {
    const sy = Math.max(0, Math.min(img.height - 1, (y + 0.5) / scale - 0.5))
    const y0 = Math.floor(sy)
    const y1 = Math.min(img.height - 1, y0 + 1)
    for (let x = 0; x < w; x++) {
      const sx = Math.max(0, Math.min(img.width - 1, (x + 0.5) / scale - 0.5))
      const x0 = Math.floor(sx)
      const x1 = Math.min(img.width - 1, x0 + 1)
      const fx = sx - x0
      const top = img.data[y0 * img.width + x0] * (1 - fx) + img.data[y0 * img.width + x1] * fx
      const bottom = img.data[y1 * img.width + x0] * (1 - fx) + img.data[y1 * img.width + x1] * fx
      data[y * w + x] = top + (bottom - top) * (sy - y0)
    }
  }
  return { width: w, height: h, data }
}

/** Adds a white margin: Tesseract's line mode misses characters that touch the edge. */
export function pad(img: GrayImage, margin: number): GrayImage {
  const width = img.width + margin * 2
  const height = img.height + margin * 2
  const data = new Uint8ClampedArray(width * height).fill(255)
  for (let y = 0; y < img.height; y++) {
    data.set(img.data.subarray(y * img.width, (y + 1) * img.width), (y + margin) * width + margin)
  }
  return { width, height, data }
}

/** Binary PGM: the simplest format Tesseract accepts, and it needs no canvas to encode. */
export function encodePgm(img: GrayImage): Uint8Array<ArrayBuffer> {
  const header = new TextEncoder().encode(`P5\n${img.width} ${img.height}\n255\n`)
  const out = new Uint8Array(header.length + img.data.length)
  out.set(header)
  out.set(img.data, header.length)
  return out
}
