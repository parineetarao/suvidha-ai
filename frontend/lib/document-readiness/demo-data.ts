/**
 * Invented samples for presentations without a document at hand. They are offered only when the
 * page is opened with ?demo=1, every result is labelled DEMO DATA, and none is stored or sent.
 * The samples skip OCR but go through the same checks as a real document.
 */
import { analyzeText } from './analyze-text'
import type { DocumentReadinessResult, DocumentType } from './types'

export interface DemoScenario {
  id: 'aadhaarReady' | 'wrongDocument' | 'blurryUnclear' | 'bankMissingIfsc' | 'incomeOutdated' | 'landNameMismatch'
  documentType: DocumentType
  ocrConfidence: number
  sampleText: string
}

export const DEMO_SCENARIOS: DemoScenario[] = [
  {
    id: 'aadhaarReady',
    documentType: 'aadhaar',
    ocrConfidence: 86,
    // An invented number that satisfies the Verhoeff checksum.
    sampleText: 'Government of India\nUnique Identification Authority of India\nTest User Patil\nDOB: 12/04/1979\nMale\n2345 6789 0124',
  },
  {
    id: 'wrongDocument',
    documentType: 'aadhaar',
    ocrConfidence: 86,
    sampleText: 'INCOME TAX DEPARTMENT\nGOVT. OF INDIA\nPermanent Account Number Card\nABCPP1234F\nName\nTEST USER PATIL\nDate of Birth\n12/04/1979',
  },
  { id: 'blurryUnclear', documentType: 'aadhaar', ocrConfidence: 22, sampleText: '.. ...   . .' },
  {
    id: 'bankMissingIfsc',
    documentType: 'bank_passbook',
    ocrConfidence: 86,
    sampleText: 'State Bank of India\nSavings Bank Passbook\nBranch: Hadapsar\nAccount Holder Name: Test User Patil\nAccount Number: 20394857612',
  },
  {
    id: 'incomeOutdated',
    documentType: 'income_certificate',
    ocrConfidence: 86,
    sampleText: 'Income Certificate\nName: Test User Patil\nAnnual Income: Rs. 118000\nIssued by Tehsildar\nDate of Issue: 14/02/2022',
  },
  {
    id: 'landNameMismatch',
    documentType: 'land_record',
    ocrConfidence: 86,
    sampleText: '7/12 Utara\nVillage Form VII\nSurvey No: 214/2A\nOwner Name: T. Patil\nVillage: Hadapsar\nArea: 1.2 Hectare',
  },
]

export function buildDemoResult({ sampleText, documentType, ocrConfidence }: DemoScenario, profileName?: string): DocumentReadinessResult {
  return { ...analyzeText({ text: sampleText, documentType, ocrConfidence, profile: { name: profileName } }), isDemo: true }
}

export function isDemoUrl(search: string): boolean {
  return new URLSearchParams(search).get('demo') === '1'
}
