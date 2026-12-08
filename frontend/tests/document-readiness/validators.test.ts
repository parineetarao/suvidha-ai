// All numbers and names here are invented.
import { describe, expect, it } from 'vitest'
import {
  findAccountNumber, findIfsc, findRationCardNumber, findUdid, isValidAadhaarNumber, validateAadhaar, validateBankPassbook, validateDrivingLicence,
  validateEshram, validateJobCard, validatePan, validatePassport, validateUdyam, validateVoterId, verhoeffCheckDigit,
} from '@/lib/document-readiness/validators'

const aadhaar = (prefix = '23456789012') => prefix + verhoeffCheckDigit(prefix)
const spaced = (n: string) => n.replace(/(\d{4})(?=\d)/g, '$1 ')

describe('Aadhaar', () => {
  it('matches the published Verhoeff example', () => {
    expect(verhoeffCheckDigit('236')).toBe('3')
  })

  it('accepts a correct number and returns only its last four digits', () => {
    const n = aadhaar()
    const r = validateAadhaar(`Unique Identification Authority of India\n${spaced(n)}`)
    expect(r).toEqual({ level: 'valid', extracted: { aadhaar: { last4: n.slice(-4), valid: true, level: 'valid' } }, reasons: [] })
  })

  it('catches every single wrong digit and every swap of neighbours', () => {
    const n = aadhaar()
    for (let i = 0; i < 12; i++) {
      for (let d = 0; d < 10; d++) if (String(d) !== n[i]) expect(isValidAadhaarNumber(n.slice(0, i) + d + n.slice(i + 1))).toBe(false)
      if (i < 11 && n[i] !== n[i + 1]) expect(isValidAadhaarNumber(n.slice(0, i) + n[i + 1] + n[i] + n.slice(i + 2))).toBe(false)
    }
  })

  it('rejects numbers starting with 0 or 1', () => {
    expect(isValidAadhaarNumber(aadhaar('13456789012'))).toBe(false)
    expect(isValidAadhaarNumber(aadhaar('03456789012'))).toBe(false)
  })

  it('reports a failed checksum as invalid', () => {
    const n = aadhaar()
    const r = validateAadhaar(`Aadhaar ${spaced(n.slice(0, 11) + ((+n[11] + 1) % 10))}`)
    expect(r.level).toBe('invalid')
    expect(r.reasons).toEqual(['aadhaarNumberUnclear'])
    expect(r.extracted.aadhaar?.valid).toBe(false)
  })

  it('repairs look-alike characters inside the number', () => {
    expect(validateAadhaar(`Aadhaar ${spaced(aadhaar()).replace('0', 'O').replace('5', 'S')}`).level).toBe('valid')
  })

  it('flags a 16-digit VID and never reads an Aadhaar number out of it', () => {
    expect(validateAadhaar(`Aadhaar\nVID : ${spaced(`${aadhaar()}5678`)}`)).toEqual({ level: 'invalid', extracted: {}, reasons: ['aadhaarVidOnly'] })
  })

  it('accepts a masked number as format only', () => {
    expect(validateAadhaar('Aadhaar XXXX XXXX 1234')).toEqual({
      level: 'format_only', extracted: { aadhaar: { last4: '1234', valid: true, level: 'format_only' } }, reasons: [],
    })
  })

  it('ignores 12-digit numbers that are something else', () => {
    for (const label of ['Account No', 'UAN', 'Enrolment No', 'Registration No']) {
      expect(validateAadhaar(`${label} ${spaced(aadhaar())}`).level).toBe('unreadable')
    }
  })

  it('reads Devanagari digits', () => {
    const deva = spaced(aadhaar()).replace(/\d/g, (d) => String.fromCharCode(0x966 + +d))
    expect(validateAadhaar(`आधार ${deva}`).level).toBe('valid')
  })
})

describe('PAN', () => {
  it('never claims more than the format', () => {
    const r = validatePan('Permanent Account Number\nABCPU1234F', ['Test User'])
    expect(r).toEqual({ level: 'format_only', extracted: { pan: { last4: '234F', valid: true, level: 'format_only' } }, reasons: [] })
  })

  it('checks the surname letter for individuals only', () => {
    expect(validatePan('ABCPU1234F', ['Test Kumar']).reasons).toEqual(['panSurnameMismatch'])
    expect(validatePan('ABCCU1234F', ['Test Kumar']).reasons).toEqual([])
    expect(validatePan('ABCPU1234F', []).reasons).toEqual([])
  })

  it('accepts a match with either the printed or the profile name, in either script', () => {
    expect(validatePan('ABCPU1234F', ['Misread Nome', 'Test User']).reasons).toEqual([])
    expect(validatePan('ABCPP1234F', ['टेस्ट पाटील']).reasons).toEqual([])
  })

  it.each([...'PCHFATBLJG'])('allows holder type %s', (c) => {
    expect(validatePan(`ABC${c}U1234F`).level).toBe('format_only')
  })

  it('rejects an unknown holder type', () => {
    expect(validatePan('ABCDE1234F')).toMatchObject({ level: 'invalid', reasons: ['idInvalid'] })
  })

  it('repairs digits read as letters', () => {
    expect(validatePan('ABCPUI234F').extracted.pan?.last4).toBe('234F')
  })

  it('is unreadable without a PAN', () => {
    expect(validatePan('INCOME TAX DEPARTMENT').level).toBe('unreadable')
  })
})

describe('other identity numbers', () => {
  it('voter ID', () => {
    expect(validateVoterId('Election Commission of India\nABC1234567').extracted.voter_id?.last4).toBe('4567')
    expect(validateVoterId('AB1234567').level).toBe('unreadable')
  })

  it.each(['MH12 20110012345', 'MH-12-2011-0012345', 'MH1220110012345', 'MH 12 2011 0012345'])('driving licence written as %s', (n) => {
    expect(validateDrivingLicence(`DL No: ${n}`)).toMatchObject({ level: 'format_only', extracted: { driving_licence: { last4: '2345' } } })
  })

  it('driving licence with an impossible state or year', () => {
    expect(validateDrivingLicence('XQ12 20110012345').level).toBe('unreadable')
    expect(validateDrivingLicence('MH12 20990012345').level).toBe('unreadable')
  })

  it('passport', () => {
    expect(validatePassport('Passport No K1234567')).toMatchObject({ level: 'format_only', extracted: { passport: { last4: '4567' } } })
    expect(validatePassport('K1234560').level).toBe('unreadable')
    expect(validatePassport('Q1234567').level).toBe('unreadable')
  })

  it('passport checksum, from the machine-readable zone', () => {
    // K is 20: 20*7 + 1*3 + 2*1 + 3*7 + 4*3 + 5*1 + 6*7 + 7*3 = 246, so the check digit is 6.
    expect(validatePassport('K1234567<6IND9001011M3001012<<<<<<<<<<<<<<04').level).toBe('valid')
    expect(validatePassport('K1234567<5IND9001011M3001012<<<<<<<<<<<<<<04').level).not.toBe('valid')
  })

  it('Udyam', () => {
    expect(validateUdyam('UDYAM-MH-12-0012345')).toMatchObject({ level: 'format_only', extracted: { udyam: { last4: '2345' } } })
    expect(validateUdyam('UDYAM-MH-12-00123').level).toBe('unreadable')
  })

  it('e-Shram needs the UAN label', () => {
    expect(validateEshram('Universal Account Number\n1234 5678 9012').extracted.eshram?.last4).toBe('9012')
    expect(validateEshram('1234 5678 9012').level).toBe('unreadable')
  })

  it('job card, UDID and ration card', () => {
    expect(validateJobCard('Job Card No: MH-12-034-056-001/123').level).toBe('format_only')
    expect(validateJobCard('MH-12-034').level).toBe('unreadable')
    expect(findUdid('UDID MH1234567890123456')?.value).toBe('MH1234567890123456')
    expect(findRationCardNumber('Ration Card No: 272012345678')).toBe('272012345678')
  })
})

describe('bank passbook', () => {
  it('reads account number and IFSC', () => {
    expect(validateBankPassbook('State Bank of India\nAccount Number: 20394857612\nIFSC: SBIN0001234')).toEqual({
      level: 'format_only', extracted: { account: { last4: '7612', valid: true, level: 'format_only' } }, reasons: [],
    })
  })

  it('reports what is missing', () => {
    expect(validateBankPassbook('State Bank of India\nAccount Number: 20394857612').reasons).toEqual(['ifscNotFound'])
    expect(validateBankPassbook('IFSC SBIN0001234')).toMatchObject({ level: 'unreadable', reasons: ['accountNumberNotFound'] })
  })

  it('repairs O/0 in an IFSC and rejects a wrong 5th character', () => {
    expect(findIfsc('IFSC: SBINO001234')).toBe('SBIN0001234')
    expect(findIfsc('IFSC: SBIN1001234')).toBeUndefined()
  })

  it('does not take a mobile number, CIF or short number as the account', () => {
    expect(findAccountNumber('Mobile: 9000000001\nCIF 88123456789')).toBeUndefined()
    expect(findAccountNumber('Account No: 12345678')).toBeUndefined()
  })
})
