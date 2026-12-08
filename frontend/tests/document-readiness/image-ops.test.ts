import { describe, expect, it } from 'vitest'
import {
  adaptiveThreshold, crop, deskew, encodePgm, estimateSkew, rotate, stretchContrast, targetSize, toGray, type GrayImage,
} from '@/lib/document-readiness/image-ops'
import { assessImageQuality } from '@/lib/document-readiness/image-quality'

const image = (width: number, height: number, at: (x: number, y: number) => number): GrayImage => ({
  width,
  height,
  data: Uint8ClampedArray.from({ length: width * height }, (_, i) => at(i % width, Math.floor(i / width))),
})

/** Rows of dark "words" on a light page. */
const page = image(800, 500, (x, y) => (y % 40 < 14 && x > 60 && x < 740 && x % 30 < 20 && x % 5 < 3 ? 20 : 235))

describe('image operations', () => {
  it('sizes images for OCR', () => {
    expect(targetSize(4000, 3000)).toEqual({ width: 2000, height: 1500 })
    expect(targetSize(400, 200)).toEqual({ width: 1200, height: 600 })
  })

  it('converts to gray', () => {
    expect([...toGray(Uint8Array.from([255, 255, 255, 255, 0, 0, 0, 255]), 2, 1).data]).toEqual([255, 0])
  })

  it('rotates by quarter turns', () => {
    const img = image(3, 2, (x, y) => y * 3 + x)
    expect(rotate(img, 90)).toMatchObject({ width: 2, height: 3 })
    expect([...rotate(rotate(img, 90), 270).data]).toEqual([...img.data])
    expect([...rotate(img, 180).data]).toEqual([5, 4, 3, 2, 1, 0])
  })

  it('stretches contrast', () => {
    const { data } = stretchContrast(image(100, 10, (x) => 100 + (x % 50)))
    expect([Math.min(...data), Math.max(...data)]).toEqual([0, 255])
  })

  it('keeps text through uneven light', () => {
    const shaded = image(800, 500, (x, y) => page.data[y * 800 + x] * (1 - x / 1600))
    const { data } = adaptiveThreshold(shaded)
    const at = (x: number, y: number) => data[y * 800 + x]
    expect([at(91, 45), at(721, 45), at(90, 70), at(720, 70)]).toEqual([0, 0, 255, 255])
  })

  it('finds and corrects a small tilt', () => {
    const tilted = deskew(page, 3)
    const angle = estimateSkew(tilted)
    expect(Math.abs(Math.abs(angle) - 3)).toBeLessThan(0.7)
    expect(Math.abs(estimateSkew(deskew(tilted, angle)))).toBeLessThan(0.7)
  })

  it('clips crops to the image', () => {
    const c = crop(page, { left: -5, top: -5, width: 20, height: 20 })
    expect(c.data.length).toBe(c.width * c.height)
    expect(c.width).toBeLessThanOrEqual(20)
  })

  it('writes a PGM file', () => {
    expect(new TextDecoder().decode(encodePgm(image(2, 1, () => 65)))).toMatch(/^P5\s2 1\s255\sAA$/)
  })
})

describe('assessImageQuality', () => {
  const size = { width: 1600, height: 1000 }

  it('accepts a sharp page', () => {
    expect(assessImageQuality(page, size)).toEqual([])
  })

  it('reports size, darkness and blur', () => {
    expect(assessImageQuality(page, { width: 200, height: 120 })).toContain('too_small')
    expect(assessImageQuality(image(800, 500, (x, y) => page.data[y * 800 + x] * 0.15), size)).toContain('too_dark')
    expect(assessImageQuality(image(800, 500, (x) => 128 + 90 * Math.sin(x / 6)), size)).toContain('possibly_blurry')
  })

  it('reports glare', () => {
    const glare = image(800, 500, (x, y) => ((x - 400) ** 2 + (y - 250) ** 2 < 120 ** 2 ? 255 : page.data[y * 800 + x] * 0.7))
    expect(assessImageQuality(glare, size)).toContain('glare')
  })
})
