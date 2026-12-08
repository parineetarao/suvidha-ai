import { describe, expect, it } from 'vitest'
import { toPoints } from '@/lib/points'

describe('toPoints', () => {
  it('splits sentences, lines and bullets, and keeps decimals together', () => {
    expect(toPoints('Rs 2.5 lakh cover. Paid to your bank; no fee\n• Apply online')).toEqual(['Rs 2.5 lakh cover', 'Paid to your bank', 'no fee', 'Apply online'])
  })
  it('splits on the Hindi full stop and drops numbering', () => {
    expect(toPoints('1. पहला लाभ। 2. दूसरा लाभ।')).toEqual(['पहला लाभ', 'दूसरा लाभ'])
  })
  it('is empty for nothing, and capped', () => {
    expect(toPoints(null)).toEqual([])
    expect(toPoints('a1. b2. c3. d4. e5. f6. g7. h8. i9. j10.', 3)).toHaveLength(3)
  })
})
