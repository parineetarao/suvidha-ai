import type { DocumentReadinessResult, DocumentType, IdKey, MaskedId, StoredDocumentReadiness } from './types'
import { displayId } from './document-registry'

const STORAGE_KEY = 'suvidha_document_readiness_v2'
/** Version 1 also kept the name read from the document, so it is deleted on sight. */
const OLD_KEYS = ['suvidha_document_readiness_v1']

/** Masked identifiers, codes and scores only: no names, fields, text or images. */
export function toStoredResult(result: DocumentReadinessResult, readinessScore?: number): StoredDocumentReadiness {
  const ids = Object.entries(result.ids) as [IdKey, MaskedId][]
  return {
    documentType: result.documentType,
    status: result.status,
    confidence: result.confidence,
    level: result.level,
    issueCodes: result.issues.map((i) => i.code),
    maskedIds: Object.fromEntries(ids.map(([key, id]) => [key, displayId(key, id.last4)])),
    score: result.score,
    completedAt: result.completedAt,
    readinessScore,
  }
}

export function loadStoredResults(): Partial<Record<DocumentType, StoredDocumentReadiness>> {
  if (typeof window === 'undefined') return {}
  try {
    for (const key of OLD_KEYS) window.localStorage.removeItem(key)
    const parsed = JSON.parse(window.localStorage.getItem(STORAGE_KEY) ?? '{}')
    return parsed && typeof parsed === 'object' ? parsed : {}
  } catch {
    // Corrupt or unreadable storage should never crash the feature.
    return {}
  }
}

export function saveStoredResult(result: DocumentReadinessResult, readinessScore?: number): void {
  if (typeof window === 'undefined' || result.isDemo) return
  try {
    const all = loadStoredResults()
    all[result.documentType] = toStoredResult(result, readinessScore)
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(all))
  } catch {
    // Storage can fail (quota, privacy mode); the feature keeps working from memory.
  }
}

export function clearStoredResults(): void {
  if (typeof window === 'undefined') return
  try {
    for (const key of [STORAGE_KEY, ...OLD_KEYS]) window.localStorage.removeItem(key)
  } catch {
    // ignore
  }
}
