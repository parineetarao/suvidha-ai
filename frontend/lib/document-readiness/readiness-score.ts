import type { DocumentReadinessResult, NameMatchLabel, ReadinessBand } from './types'

/**
 * Document score, 0-100. Each part is worth its weight times how well it did (0-1). Parts that do
 * not apply, such as the name when no profile name is known, are left out and the rest scaled up.
 *
 *   quality  15  each photo problem (blur, glare, size, ...) costs a quarter
 *   type     25  looks like the requested document: 1, cannot tell: 0.4, another document: 0
 *   keyField 35  the main number or detail: read and well-formed 1, breaks a rule 0.25, not read 0
 *   name     15  same as the profile 1, small difference 0.7, different 0
 *   date     10  in date 1, expired or older than a year 0.3
 *
 * Some problems cap the total, because good light cannot make up for the wrong document.
 */
export const SCORE_WEIGHTS = { quality: 15, type: 25, keyField: 35, name: 15, date: 10 } as const
export const SCORE_CAPS = { unreadable: 20, wrongDocument: 30, keyFieldFailed: 54 } as const
export const BAND_READY = 80
export const BAND_REVIEW = 55

export function bandFor(score: number): ReadinessBand {
  return score >= BAND_READY ? 'ready' : score >= BAND_REVIEW ? 'review' : 'fix'
}

type Scorable = Pick<DocumentReadinessResult, 'quality' | 'typeMatch' | 'level' | 'checks' | 'status'>

export function scoreDocument(r: Scorable, nameLabel: NameMatchLabel): number {
  const check = (key: string) => r.checks.find((c) => c.key === key)
  const parts: [number, number][] = [[SCORE_WEIGHTS.quality, Math.max(0, 1 - r.quality.length * 0.25)]]
  if (check('type')) parts.push([SCORE_WEIGHTS.type, { match: 1, unknown: 0.4, mismatch: 0 }[r.typeMatch]])
  if (check('format')) parts.push([SCORE_WEIGHTS.keyField, { valid: 1, format_only: 1, invalid: 0.25, unreadable: 0 }[r.level]])
  if (nameLabel !== 'insufficient') parts.push([SCORE_WEIGHTS.name, { match: 1, minor_variation: 0.7, mismatch: 0 }[nameLabel]])
  const date = check('date')
  if (date) parts.push([SCORE_WEIGHTS.date, date.passed ? 1 : 0.3])

  const total = parts.reduce((sum, [weight]) => sum + weight, 0)
  const score = (100 * parts.reduce((sum, [weight, value]) => sum + weight * value, 0)) / total
  const cap =
    r.status === 'unclear' || r.status === 'error' ? SCORE_CAPS.unreadable
    : r.typeMatch === 'mismatch' ? SCORE_CAPS.wrongDocument
    : check('format')?.passed === false ? SCORE_CAPS.keyFieldFailed
    : 100
  return Math.round(Math.min(score, cap))
}

export interface ReadinessScoreOutput {
  score: number
  band: ReadinessBand
  documentsRequired: number
  documentsChecked: number
  documentsReady: number
  documentsNeedingAttention: number
}

/**
 * Application score: the average over required documents, where a missing one counts as 0.
 * The band is "ready" only when no document is missing or flagged, however high the average is.
 */
export function computeReadinessScore(items: { required: boolean; result?: DocumentReadinessResult }[]): ReadinessScoreOutput {
  const checked = items.flatMap((i) => (i.result ? [i.result] : []))
  const counted = items.filter((i) => i.required || i.result)
  const score = counted.length === 0 ? 0 : Math.round(counted.reduce((sum, i) => sum + (i.result?.score ?? 0), 0) / counted.length)
  const ready = checked.filter((r) => r.status === 'ready').length
  const allReady = counted.every((i) => i.result?.status === 'ready')
  const band = bandFor(score)
  return {
    score,
    band: band === 'ready' && !allReady ? 'review' : band,
    documentsRequired: items.filter((i) => i.required).length,
    documentsChecked: checked.length,
    documentsReady: ready,
    documentsNeedingAttention: checked.length - ready,
  }
}
