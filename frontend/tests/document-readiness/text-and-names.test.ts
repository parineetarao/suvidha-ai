import { describe, expect, it } from 'vitest'
import { compareNames, transliterateName } from '@/lib/document-readiness/name-matching'
import { findDates, normalizeOcrDigits, parseDate, redactIds } from '@/lib/document-readiness/text-utils'
import { verhoeffCheckDigit } from '@/lib/document-readiness/validators'

describe('redactIds', () => {
  const n = `23456789012${verhoeffCheckDigit('23456789012')}`

  it.each([
    ['Aadhaar', n.replace(/(\d{4})(?=\d)/g, '$1 '), n.slice(0, 8)],
    ['PAN', 'ABCPU1234F', 'ABCPU1'],
    ['voter ID', 'ABC1234567', 'ABC123'],
    ['passport', 'K1234567', 'K123'],
    ['driving licence', 'MH12 20110012345', '2011001'],
    ['account', '20394857612', '2039485'],
    ['UDID', 'MH1234567890123456', '123456789012'],
  ])('masks a %s number', (_, value, secret) => {
    const out = redactIds(`Number: ${value} end`)
    expect(out.replace(/\s/g, '')).not.toContain(secret)
    expect(out).toContain('end')
  })

  it('keeps dates and amounts', () => {
    expect(redactIds('DOB 12/04/1979 Income 118000')).toBe('DOB 12/04/1979 Income 118000')
  })
})

describe('dates and digits', () => {
  it('reads common formats', () => {
    expect(findDates('Issued 14/02/2022')[0]).toMatchObject({ day: 14, month: 2, year: 2022 })
    expect(parseDate('31/02/2022')).toBeUndefined()
  })

  it('converts Devanagari digits', () => {
    expect(normalizeOcrDigits('१२३')).toBe('123')
  })
})

describe('compareNames', () => {
  it.each([
    ['Test User', 'TEST USER', 'match'],
    ['Test User', 'User Test', 'match'],
    ['Test Kumar User', 'Test K User', 'match'],
    ['Test Kumar User', 'T. User', 'minor_variation'],
    ['Test User', 'Someone Else', 'mismatch'],
    ['', 'Test User', 'insufficient'],
    ['राजेश पाटील', 'Rajesh Patil', 'match'],
  ] as const)('%s / %s is %s', (a, b, label) => {
    expect(compareNames(a, b).label).toBe(label)
  })

  it('never calls names in different scripts a mismatch', () => {
    expect(compareNames('राजेश पाटील', 'Sunita Deshmukh').label).toBe('insufficient')
  })

  it('transliterates Devanagari', () => {
    expect(transliterateName('पाटील').toLowerCase()).toMatch(/^pa+t/)
  })
})
