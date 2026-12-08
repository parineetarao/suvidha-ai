import { resize, type GrayImage } from './image-ops'
import type { ImageQualityCode } from './types'

const MIN_LONG_SIDE = 640
const MIN_SHORT_SIDE = 360
const ANALYSIS_LONG_SIDE = 800

/**
 * Quick checks on the photo itself. They only ever produce tips, never a hard failure: lighting,
 * scanners and phone cameras vary too much to be certain from pixels alone.
 * `original` is the size of the uploaded image, before it was scaled for OCR.
 */
export function assessImageQuality(img: GrayImage, original: { width: number; height: number }): ImageQualityCode[] {
  const found: ImageQualityCode[] = []
  const longSide = Math.max(original.width, original.height)
  if (longSide < MIN_LONG_SIDE || Math.min(original.width, original.height) < MIN_SHORT_SIDE) found.push('too_small')

  const small = resize(img, Math.min(1, ANALYSIS_LONG_SIDE / Math.max(img.width, img.height)))
  const { data } = small

  let sum = 0
  let sumSq = 0
  for (const v of data) {
    sum += v
    sumSq += v * v
  }
  const mean = sum / data.length
  const stdDev = Math.sqrt(Math.max(0, sumSq / data.length - mean * mean))
  if (mean < 55) found.push('too_dark')
  else if (mean > 250) found.push('too_bright')
  if (stdDev < 14) found.push('low_contrast')

  if (looksBlurry(small)) found.push('possibly_blurry')
  if (hasGlare(small)) found.push('glare')
  return found
}

/**
 * Blur spreads an edge over several pixels. Comparing the steepest one-pixel steps with the
 * contrast over five pixels at the same places measures that spread, independent of how much
 * text there is or how dark it is.
 */
function looksBlurry({ width: w, height: h, data }: GrayImage): boolean {
  let strong = 0
  let sharpness = 0
  for (let y = 1; y < h - 1; y++) {
    for (let x = 3; x < w - 3; x++) {
      const i = y * w + x
      const step = Math.abs(data[i + 1] - data[i])
      const left = Math.abs(data[i] - data[i - 1])
      const right = Math.abs(data[i + 2] - data[i + 1])
      if (step < left || step < right) continue // only the steepest point of each edge
      const wide = Math.abs(data[i + 3] - data[i - 2])
      if (wide < 50) continue
      strong++
      sharpness += Math.min(1, step / wide)
    }
  }
  if (strong < 50) return false // too few edges to judge; low_contrast covers this case
  return sharpness / strong < 0.4
}

/** Glare is a patch of pure white on paper that is clearly darker than white elsewhere. */
function hasGlare({ width: w, height: h, data }: GrayImage): boolean {
  const cell = 16
  const means: number[] = []
  for (let cy = 0; cy + cell <= h; cy += cell) {
    for (let cx = 0; cx + cell <= w; cx += cell) {
      let total = 0
      for (let y = cy; y < cy + cell; y++) for (let x = cx; x < cx + cell; x++) total += data[y * w + x]
      means.push(total / (cell * cell))
    }
  }
  if (means.length === 0) return false
  means.sort((a, b) => a - b)
  const paper = means[Math.floor(means.length * 0.6)]
  const blown = means.filter((m) => m >= 250).length / means.length
  return paper < 238 && blown > 0.01 && blown < 0.35
}
