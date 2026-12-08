/**
 * Client for the application-preparation endpoints (backend/app/api/v1/scheme_kit.py, apply_ui.py).
 *
 * Privacy: these calls are anonymous. No cookie, no Authorization header and no referrer go with
 * them, so the eligibility facts in a readiness request are never tied to an account. The readiness
 * request is the only one that carries anything about the user, and only the kit's `needs`.
 */
import { API_BASE_URL } from '@/lib/api-client'
import type { CSCOut } from '@/lib/csc'
import type { FieldKey } from '@/lib/document-readiness/types'
import type { Lang } from '@/lib/strings'

/**
 * Key of an eligibility fact. The list belongs to the backend and grows: the flow reads the fields
 * to ask from the kit's `profile_fields`, never from a list of keys here.
 */
export type NeedKey = string

export type Sensitivity = 'normal' | 'personal' | 'sensitive'

export interface KitOption {
  value: string
  label: string
  label_en: string
}

export interface KitField {
  key: string
  label: string
  label_en: string
  type: 'text' | 'number' | 'select' | 'date' | 'yesno'
  options: KitOption[]
  sensitivity: Sensitivity
  why: string
  why_en: string
  can_skip: boolean
  /** Archetype name. Scheme questions only. */
  group?: string
}

export interface KitDocument {
  key: string
  label: string
  label_en: string
  /** A Task 7 document type id; unknown ids are treated as "other". */
  doc_type: string
  prefills: FieldKey[]
}

export interface KitPortal {
  /** Set only when the backend judged the host a government domain. */
  url: string | null
  host: string | null
  is_government_domain: boolean
  is_document: boolean
  source_url: string | null
  myscheme_url: string
}

export interface KitPortalForm {
  portal_name: string
  portal_url: string
  host: string
  verified_on: string
  steps: string[]
  fields: { official_label: string; maps_to: string | null }[]
  upload_specs: unknown[]
}

export interface ApplyKit {
  kit_version: number
  scheme_code: string
  /** UUID, for the applications API. */
  scheme_id: string
  name: string
  name_en: string
  language: string
  archetypes: string[]
  needs: NeedKey[]
  documents: KitDocument[]
  profile_fields: KitField[]
  scheme_questions: KitField[]
  groups: Record<string, string>
  declarations: { key: string; label: string; label_en: string }[]
  steps: string[]
  warning: string | null
  rejection_risks: { risk: string; fix: string }[]
  portal: KitPortal
  portal_form: KitPortalForm | null
  privacy: {
    sent: { field: string; label?: string; purpose: string; sensitivity: Sensitivity }[]
    never_sent: string[]
    stored_on_server: boolean
  }
}

export type ReadinessProfile = Record<NeedKey, string | number | boolean>

export interface ReadinessRequest {
  profile: ReadinessProfile
  /** Document key -> 0..100 from the check on the device. */
  documents: Record<string, number>
  /** Keys of the scheme questions that have an answer. Never the answers. */
  answered: string[]
  confirmations: Record<string, boolean>
  language: string
}

export interface ReadinessIssue {
  kind: 'eligibility' | 'profile' | 'document' | 'question' | 'declaration'
  key: string | null
  text: string
  fix: string
}

export interface ReadinessResponse {
  score: number
  level: 'ready' | 'almost' | 'not_ready' | 'not_eligible'
  status: 'likely_match' | 'check_eligibility' | 'not_eligible'
  breakdown: { documents: number; eligibility: number; details: number }
  eligibility: { matched_count: number; unknown_count: number; violation_count: number }
  issues: ReadinessIssue[]
}

export interface UiStringsResponse {
  language: string
  version: string
  strings: Record<string, string>
}

/** A centre found by place name has no distance. */
export type CscInArea = Omit<CSCOut, 'distance_km'> & { distance_km: number | null }

export class ApplyApiError extends Error {
  constructor(readonly status: number) {
    super(`Request failed with status ${status}`)
  }
}

/** "hi-IN" -> "hi", the form the backend takes. */
export function apiLanguage(lang: Lang): string {
  return lang.split('-')[0]
}

async function request<T>(path: string, body?: unknown, signal?: AbortSignal): Promise<T> {
  let res: Response
  try {
    res = await fetch(`${API_BASE_URL}${path}`, {
      method: body === undefined ? 'GET' : 'POST',
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
      credentials: 'omit',
      referrerPolicy: 'no-referrer',
      signal,
    })
  } catch {
    throw new ApplyApiError(0)
  }
  if (!res.ok) throw new ApplyApiError(res.status)
  return res.json() as Promise<T>
}

export function getApplyKit(code: string, lang: Lang, signal?: AbortSignal): Promise<ApplyKit> {
  return request<ApplyKit>(`/schemes/${encodeURIComponent(code)}/apply-kit?lang=${apiLanguage(lang)}`, undefined, signal)
}

export function postReadiness(code: string, body: ReadinessRequest, signal?: AbortSignal): Promise<ReadinessResponse> {
  return request<ReadinessResponse>(`/schemes/${encodeURIComponent(code)}/readiness`, body, signal)
}

/** Every fixed text of the flow in one language. The body holds the language and nothing else. */
export function fetchUiStrings(lang: Lang): Promise<UiStringsResponse> {
  return request<UiStringsResponse>('/schemes/ui-strings', { language: apiLanguage(lang) })
}

/** Centres in a place the user picked from a list and typed: no location is involved. */
export function getCscsInArea(state: string, district: string): Promise<CscInArea[]> {
  const params = new URLSearchParams({ state, district })
  return request<CscInArea[]>(`/csc/in-area?${params.toString()}`)
}

/** Centres near a position the user agreed to share once. The position is not kept anywhere by the caller. */
export function getCscsNearby(lat: number, lng: number, radiusKm = 25): Promise<CscInArea[]> {
  const params = new URLSearchParams({ lat: String(lat), lng: String(lng), radius_km: String(radiusKm) })
  return request<CscInArea[]>(`/csc/nearby?${params.toString()}`)
}
