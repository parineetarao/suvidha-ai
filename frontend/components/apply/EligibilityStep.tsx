'use client'

import { AlertTriangle, CheckCircle2, HelpCircle } from 'lucide-react'
import { displayValue } from '@/lib/apply/pack'
import type { UiKey } from '@/lib/apply/ui-strings'
import { Notice, Section, StepNav, StepTitle, type ReadinessState, type StepProps } from './parts'

const STATUS_TEXT: Record<'likely_match' | 'check_eligibility' | 'not_eligible', { title: UiKey; body: UiKey }> = {
  likely_match: { title: 'eligibility.likely', body: 'eligibility.likely_body' },
  check_eligibility: { title: 'eligibility.check', body: 'eligibility.check_body' },
  not_eligible: { title: 'eligibility.no', body: 'eligibility.no_body' },
}

export function ReadinessProblem({ readiness, t }: { readiness: ReadinessState; t: StepProps['t'] }) {
  if (readiness.loading && !readiness.data) return <Notice role="status">{t('readiness.loading')}</Notice>
  if (readiness.error === undefined) return null
  return <Notice tone="bad" role="alert">{t(readiness.error === 422 ? 'readiness.invalid' : 'readiness.failed')}</Notice>
}

/** Step 1: a first look at eligibility from what the search already knew, before any document is asked for. */
export function EligibilityStep({ kit, t, state, readiness }: StepProps) {
  const known = kit.profile_fields.filter((f) => state.common.facts[f.key]?.trim() && !state.scheme.skipped.includes(f.key))
  const data = readiness.data
  const reasons = data?.issues.filter((i) => i.kind === 'eligibility') ?? []
  const unknown = data?.issues.filter((i) => i.kind === 'profile') ?? []
  const Icon = data?.status === 'likely_match' ? CheckCircle2 : data?.status === 'not_eligible' ? AlertTriangle : HelpCircle
  const tone = data?.status === 'likely_match' ? 'good' : data?.status === 'not_eligible' ? 'bad' : 'warn'

  return (
    <div className="space-y-3">
      <StepTitle title={t('eligibility.title')} intro={t('eligibility.intro')} />

      <Section title={t('eligibility.based_on')}>
        {known.length ? (
          <ul className="flex flex-wrap gap-1.5" data-testid="eligibility-facts">
            {known.map((f) => (
              <li key={f.key} className="text-[12px] bg-[#F4F1EC] border border-[#E7E0D8] rounded-full px-2.5 py-1">
                <span className="text-[#78716C]">{f.label}:</span> <span className="font-bold text-[#1C1917]">{displayValue(f, state.common.facts[f.key])}</span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-[12.5px] text-[#57534E] leading-[1.6]">{kit.profile_fields.length ? t('eligibility.nothing_known') : t('eligibility.no_facts_needed')}</p>
        )}
      </Section>

      <ReadinessProblem readiness={readiness} t={t} />

      {data && (
        <Notice tone={tone} role="status">
          <div className="flex items-start gap-2" data-testid="eligibility-status" data-status={data.status}>
            <Icon size={18} className="flex-shrink-0 mt-0.5" aria-hidden="true" />
            <div>
              <p className="font-bold text-[13.5px]">{t(STATUS_TEXT[data.status].title)}</p>
              <p>{t(STATUS_TEXT[data.status].body)}</p>
              {reasons.length > 0 && (
                <ul className="list-disc pl-5 mt-1.5 space-y-1">
                  {reasons.map((issue) => (
                    <li key={issue.text}>
                      {issue.text}
                      <span className="block opacity-80">{issue.fix}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </Notice>
      )}

      {unknown.length > 0 && (
        <Section title={t('eligibility.unknown_title')}>
          <ul className="list-disc pl-5 space-y-1 text-[12.5px] text-[#57534E]">
            {unknown.map((issue) => (
              <li key={issue.text}>{issue.text}</li>
            ))}
          </ul>
        </Section>
      )}

      {kit.warning && <Notice tone="warn">{kit.warning}</Notice>}

      <StepNav
        t={t}
        onBack={() => state.goTo('consent')}
        onNext={() => state.goTo('documents')}
        nextLabel={data?.status === 'not_eligible' ? t('eligibility.continue_anyway') : undefined}
      />
    </div>
  )
}
