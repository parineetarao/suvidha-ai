'use client'

/**
 * State of the application-preparation flow for one scheme, shared by every step.
 *
 * The common profile and the scheme state are mirrored to sessionStorage on every change (nothing is
 * written before the first change). Checked documents stay in this hook's memory. After 30 idle
 * minutes, or on "Clear my data", all of it is dropped.
 */
import { useCallback, useEffect, useRef, useState } from 'react'
import type { DocumentReadinessResult } from '@/lib/document-readiness/types'
import { clearApplySession, expireIfIdle, msUntilExpiry, readApplySession, touchApplySession, writeApplySession } from './session-store'
import { applySuggestion, EMPTY_COMMON, EMPTY_SCHEME, factsFromSearchProfile, maskIdNumbers, toDocState, type CommonProfile, type DocState, type SchemeState, type StepId, type Suggestion } from './state'
import { clearTracker } from './tracker'

const COMMON = 'common'
const SEARCH_PROFILE = 'search-profile'
const TOUCH_EVERY_MS = 30_000

/**
 * Called by a search page before it opens the flow: hands over the eligibility facts it understood
 * from the search, through sessionStorage and never through the address of the page.
 */
export function saveSearchProfile(profile: Record<string, unknown>): void {
  const facts = factsFromSearchProfile(profile)
  if (Object.keys(facts).length) writeApplySession(SEARCH_PROFILE, facts)
}

function loadCommon(): CommonProfile {
  const stored = readApplySession<CommonProfile>(COMMON) ?? EMPTY_COMMON
  const searched = readApplySession<CommonProfile['facts']>(SEARCH_PROFILE) ?? {}
  // What the user entered or confirmed here wins over what the search understood.
  return { facts: { ...searched, ...stored.facts }, details: { ...stored.details } }
}

export function useApplyState(schemeCode: string) {
  const schemeKey = `scheme.${schemeCode}`
  const [common, setCommonState] = useState<CommonProfile>(EMPTY_COMMON)
  const [scheme, setSchemeState] = useState<SchemeState>(EMPTY_SCHEME)
  const [results, setResults] = useState<Record<string, DocumentReadinessResult>>({})
  const [ready, setReady] = useState(false)
  /** Raised when the data is cleared, so components holding files and previews are remounted. */
  const [epoch, setEpoch] = useState(0)
  const commonRef = useRef(common)
  const schemeRef = useRef(scheme)
  const lastTouch = useRef(0)

  const setCommon = useCallback((next: CommonProfile, persist = true) => {
    commonRef.current = next
    setCommonState(next)
    if (persist) writeApplySession(COMMON, next)
  }, [])

  const setScheme = useCallback(
    (next: SchemeState, persist = true) => {
      schemeRef.current = next
      setSchemeState(next)
      if (persist) writeApplySession(schemeKey, next)
    },
    [schemeKey],
  )

  const forget = useCallback(() => {
    setCommon(EMPTY_COMMON, false)
    setScheme(EMPTY_SCHEME, false)
    setResults({})
    setEpoch((n) => n + 1)
  }, [setCommon, setScheme])

  useEffect(() => {
    setCommon(loadCommon(), false)
    setScheme({ ...EMPTY_SCHEME, ...(readApplySession<SchemeState>(schemeKey) ?? {}) }, false)
    setResults({})
    setReady(true)
  }, [schemeKey, setCommon, setScheme])

  // Idle limit: wipe when the time is up, even if the page is only being looked at.
  useEffect(() => {
    let timer: ReturnType<typeof setTimeout> | undefined
    const arm = () => {
      const left = msUntilExpiry()
      if (left <= 0) return
      timer = setTimeout(() => {
        if (expireIfIdle()) forget()
        else arm() // the flow was used in the meantime
      }, left + 100)
    }
    arm()
    return () => clearTimeout(timer)
  }, [common, scheme, forget])

  /** Any use of the flow counts as activity, at most twice a minute. */
  const touch = useCallback(() => {
    const now = Date.now()
    if (now - lastTouch.current < TOUCH_EVERY_MS) return
    lastTouch.current = now
    touchApplySession()
  }, [])

  const patchScheme = useCallback((patch: Partial<SchemeState>) => setScheme({ ...schemeRef.current, ...patch }), [setScheme])
  const goTo = useCallback((step: StepId) => patchScheme({ step }), [patchScheme])

  const setFact = useCallback(
    (key: string, value: string) => {
      setCommon({ ...commonRef.current, facts: { ...commonRef.current.facts, [key]: value } })
      if (schemeRef.current.skipped.includes(key)) patchScheme({ skipped: schemeRef.current.skipped.filter((k) => k !== key) })
    },
    [setCommon, patchScheme],
  )

  /** Free text is stored without anything that looks like a full ID number. Numbers, dates and choices are kept as they are. */
  const setAnswer = useCallback(
    (key: string, value: string, freeText: boolean) =>
      patchScheme({ answers: { ...schemeRef.current.answers, [key]: freeText ? maskIdNumbers(value) : value }, skipped: schemeRef.current.skipped.filter((k) => k !== key) }),
    [patchScheme],
  )

  const setSkipped = useCallback(
    (key: string, skip: boolean) => {
      const rest = schemeRef.current.skipped.filter((k) => k !== key)
      patchScheme({ skipped: skip ? [...rest, key] : rest })
    },
    [patchScheme],
  )

  const setConfirmation = useCallback(
    (key: string, value: boolean) => patchScheme({ confirmations: { ...schemeRef.current.confirmations, [key]: value } }),
    [patchScheme],
  )

  const setDoc = useCallback((docKey: string, doc: DocState | null) => {
    const docs = { ...schemeRef.current.docs }
    if (doc) docs[docKey] = doc
    else delete docs[docKey]
    patchScheme({ docs })
  }, [patchScheme])

  /** A finished check, or null when the photo was removed. */
  const setScanResult = useCallback(
    (docKey: string, result: DocumentReadinessResult | null) => {
      setResults((prev) => {
        const next = { ...prev }
        if (result) next[docKey] = result
        else delete next[docKey]
        return next
      })
      const previous = schemeRef.current.docs[docKey]
      if (result) setDoc(docKey, toDocState(result, previous))
      else if (previous?.status === 'scanned') setDoc(docKey, null)
    },
    [setDoc],
  )

  const decideSuggestion = useCallback(
    (docKey: string, suggestion: Suggestion, use: boolean) => {
      if (use) {
        const next = applySuggestion(commonRef.current, schemeRef.current, docKey, suggestion)
        if (next.common !== commonRef.current) setCommon(next.common)
        setScheme(next.scheme)
        return
      }
      const doc = schemeRef.current.docs[docKey]
      if (doc) setDoc(docKey, { ...doc, decided: { ...doc.decided, [suggestion.id]: 'skipped' } })
    },
    [setCommon, setScheme, setDoc],
  )

  /** "Clear my data": the stored state, the common profile, the checked documents and their previews. */
  const clearAll = useCallback(
    (alsoTracker: boolean) => {
      clearApplySession()
      if (alsoTracker) clearTracker()
      forget()
    },
    [forget],
  )

  return {
    ready, epoch, common, scheme, results,
    touch, goTo, patchScheme, setFact, setAnswer, setSkipped, setConfirmation, setDoc, setScanResult, decideSuggestion, clearAll,
  }
}

export type ApplyState = ReturnType<typeof useApplyState>
