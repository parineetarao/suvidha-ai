'use client'

import { useEffect, useMemo, useState } from 'react'
import type { Lang } from '@/lib/strings'
import { apiLanguage, ApplyApiError, postReadiness, type ApplyKit, type ReadinessResponse } from './api'
import { toReadinessRequest, type CommonProfile, type SchemeState } from './state'

export interface Readiness {
  data?: ReadinessResponse
  loading: boolean
  /** HTTP status of the failed request; 0 when the server could not be reached. */
  error?: number
}

/**
 * The server's eligibility and readiness answer for the current inputs. Asked again, after a short
 * pause, only when the request body itself changes; typing an answer changes nothing in it beyond
 * the fact that the question is answered.
 */
export function useReadiness(kit: ApplyKit | undefined, common: CommonProfile, scheme: SchemeState, lang: Lang, enabled: boolean): Readiness {
  const body = useMemo(() => (kit && enabled ? JSON.stringify(toReadinessRequest(kit, common, scheme, apiLanguage(lang))) : null), [kit, common, scheme, lang, enabled])
  const code = kit?.scheme_code
  const [state, setState] = useState<Readiness>({ loading: false })

  useEffect(() => {
    if (!body || !code) return
    const controller = new AbortController()
    setState((prev) => ({ data: prev.data, loading: true }))
    const timer = setTimeout(() => {
      postReadiness(code, JSON.parse(body), controller.signal).then(
        (data) => setState({ data, loading: false }),
        (err) => {
          if (!controller.signal.aborted) setState({ loading: false, error: err instanceof ApplyApiError ? err.status : 0 })
        },
      )
    }, 250)
    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [body, code])

  return state
}
