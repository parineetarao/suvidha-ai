'use client'

/**
 * Application preparation for one scheme. The same component is the Full-mode "Application Prep"
 * tab, the "Prepare application" button and the /apply/[code] page.
 *
 * We prepare; the government portal receives the application. Nothing here submits anything,
 * copies an official form or checks a document with its issuer.
 */
import { useEffect, useRef, useState, type ComponentType } from 'react'
import { ApplyApiError, getApplyKit, type ApplyKit } from '@/lib/apply/api'
import { STEPS, type StepId } from '@/lib/apply/state'
import { useApplyStrings, type UiKey } from '@/lib/apply/ui-strings'
import { useApplyState } from '@/lib/apply/use-apply-state'
import { useReadiness } from '@/lib/apply/use-readiness'
import { stopSpeech } from '@/lib/document-readiness/speech'
import type { Lang } from '@/lib/strings'
import { cn } from '@/lib/utils'
import { ClearDataButton } from './ClearDataButton'
import { ConsentStep } from './ConsentStep'
import { DocumentsStep } from './DocumentsStep'
import { EligibilityStep } from './EligibilityStep'
import { HandoffStep } from './HandoffStep'
import { PackStep } from './PackStep'
import { Notice, type StepProps } from './parts'
import { ProfileStep } from './ProfileStep'
import { QuestionsStep } from './QuestionsStep'
import { ReviewStep } from './ReviewStep'
import './print.css'

const STEP_VIEW: Record<StepId, { title: UiKey; View: ComponentType<StepProps> }> = {
  consent: { title: 'step.consent', View: ConsentStep },
  eligibility: { title: 'step.eligibility', View: EligibilityStep },
  documents: { title: 'step.documents', View: DocumentsStep },
  profile: { title: 'step.profile', View: ProfileStep },
  questions: { title: 'step.questions', View: QuestionsStep },
  review: { title: 'step.review', View: ReviewStep },
  pack: { title: 'step.pack', View: PackStep },
  handoff: { title: 'step.handoff', View: HandoffStep },
}

/** Steps that show the server's eligibility and readiness answer. */
const NEEDS_READINESS: StepId[] = ['eligibility', 'review', 'pack']

type KitLoad = { kit?: ApplyKit; error?: 'not_found' | 'failed' }

export function ApplyFlow({ schemeCode, lang }: { schemeCode: string; lang: Lang }) {
  const t = useApplyStrings(lang)
  const state = useApplyState(schemeCode)
  const [load, setLoad] = useState<KitLoad>({})
  const [attempt, setAttempt] = useState(0)
  const top = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!schemeCode) return
    const controller = new AbortController()
    setLoad({})
    getApplyKit(schemeCode, lang, controller.signal).then(
      (kit) => setLoad({ kit }),
      (err) => {
        if (!controller.signal.aborted) setLoad({ error: err instanceof ApplyApiError && err.status === 404 ? 'not_found' : 'failed' })
      },
    )
    return () => controller.abort()
  }, [schemeCode, lang, attempt])

  const kit = load.kit?.scheme_code === schemeCode ? load.kit : undefined
  const step: StepId = state.scheme.consent ? state.scheme.step : 'consent'
  const readiness = useReadiness(kit, state.common, state.scheme, lang, state.ready && state.scheme.consent && NEEDS_READINESS.includes(step))

  // A new step starts at its top, for the eyes and for a screen reader.
  const shown = useRef<StepId | null>(null)
  useEffect(() => {
    if (!kit) return
    const first = shown.current === null
    shown.current = step
    if (first) return
    stopSpeech()
    top.current?.querySelector<HTMLElement>('[data-step-title]')?.focus({ preventScroll: true })
    top.current?.scrollIntoView({ block: 'start' })
  }, [step, kit])
  useEffect(() => stopSpeech, [])

  if (!schemeCode) return <Notice>{t('flow.no_scheme')}</Notice>

  const { View } = STEP_VIEW[step]
  const index = STEPS.indexOf(step)

  return (
    <div ref={top} className="max-w-[720px] mx-auto space-y-3 scroll-mt-4" onPointerDown={state.touch} onKeyDown={state.touch} data-testid="apply-flow" data-step={step}>
      <header className="apply-no-print space-y-2">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <p className="text-[11px] font-bold uppercase tracking-wide text-[#E8690B]">{t('app.title')}</p>
            <h1 className="text-[16px] font-bold text-[#1C1917] leading-[1.35] break-words">{kit?.name ?? t('flow.loading')}</h1>
          </div>
          <ClearDataButton t={t} onClear={state.clearAll} />
        </div>
        <p className="text-[12px] text-[#57534E] leading-[1.5]">{t('app.principle')}</p>
        {kit && (
          <nav aria-label={t('flow.steps_label')}>
            <ol className="flex gap-1">
              {STEPS.map((id, i) => {
                const reachable = state.scheme.consent && id !== step
                return (
                  <li key={id} className="flex-1 min-w-0">
                    <button
                      type="button"
                      disabled={!reachable}
                      aria-current={id === step ? 'step' : undefined}
                      aria-label={t('flow.step_of', { n: i + 1, total: STEPS.length, name: t(STEP_VIEW[id].title) })}
                      title={t(STEP_VIEW[id].title)}
                      onClick={() => state.goTo(id)}
                      className="w-full py-2 group"
                    >
                      <span className={cn('block h-1.5 rounded-full transition-colors', i < index ? 'bg-[#1A6B3C]' : i === index ? 'bg-[#E8690B]' : 'bg-[#E7E0D8] group-enabled:group-hover:bg-[#D6D0C7]')} />
                    </button>
                  </li>
                )
              })}
            </ol>
            <p className="text-[12px] font-semibold text-[#57534E]" aria-hidden="true">
              {t('flow.step_of', { n: index + 1, total: STEPS.length, name: t(STEP_VIEW[step].title) })}
            </p>
          </nav>
        )}
      </header>

      {load.error && (
        <Notice tone="bad" role="alert">
          {t(load.error === 'not_found' ? 'flow.not_found' : 'flow.failed')}
          {load.error === 'failed' && (
            <button type="button" className="ml-2 underline font-bold" onClick={() => setAttempt((n) => n + 1)}>
              {t('flow.retry')}
            </button>
          )}
        </Notice>
      )}
      {!kit && !load.error && <Notice role="status">{t('flow.loading')}</Notice>}
      {kit && state.ready && <View kit={kit} lang={lang} t={t} state={state} readiness={readiness} />}
    </div>
  )
}
