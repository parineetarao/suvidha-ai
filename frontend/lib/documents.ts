/**
 * Client binding for POST /documents/verify (backend/app/api/v1/documents.py). The payload holds
 * check results and one masked identifier. Never add names, fields, text or images to it.
 */
import { apiPost } from "@/lib/api-client"
import { DOCUMENT_REGISTRY } from "@/lib/document-readiness/document-registry"
import type { CheckKey, DocumentReadinessResult, DocumentType } from "@/lib/document-readiness/types"

export interface DocumentVerifyIn {
  doc_type: DocumentType
  checks: Partial<Record<CheckKey, boolean>>
  /** null: this document has no format, or no checksum, that can be checked. */
  format_valid: boolean | null
  checksum_valid: boolean | null
  /** Four dots and the last four characters. */
  masked_id: string | null
}

export interface VerificationResult {
  id: string
  document_type: string
  verification_status: string
  masked_identifier: string | null
  checked_at: string
}

export function toVerifyPayload(result: DocumentReadinessResult): DocumentVerifyIn {
  // For a wrong document, its own format and number say nothing about the requested one.
  const wrong = result.typeMatch === "mismatch"
  const relevant = result.checks.filter((c) => !wrong || c.key === "readable" || c.key === "type")
  const checks = Object.fromEntries(relevant.map((c) => [c.key, c.passed])) as Partial<Record<CheckKey, boolean>>
  const { localCheck } = DOCUMENT_REGISTRY[result.detectedType ?? result.documentType]
  const hasFormat = localCheck === "checksum" || localCheck === "format"
  const id = wrong ? undefined : Object.values(result.ids)[0]
  return {
    doc_type: result.documentType,
    checks,
    format_valid: hasFormat ? (checks.format ?? null) : null,
    checksum_valid: checks.checksum ?? null,
    masked_id: id ? `••••${id.last4}` : null,
  }
}

export function saveDocumentCheck(result: DocumentReadinessResult): Promise<VerificationResult> {
  return apiPost<VerificationResult>("/documents/verify", toVerifyPayload(result))
}
