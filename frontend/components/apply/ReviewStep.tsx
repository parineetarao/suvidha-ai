'use client'

import { CheckCircle2 } from 'lucide-react'
import type { ApplyKit, ReadinessIssue, ReadinessResponse } from '@/lib/apply/api'
import { checkConsistency, type ConsistencyCode, type ConsistencyIssue } from '@/lib/apply/consistency'
import type { Translate, UiKey } from '@/lib/apply/ui-strings'
import { ReadinessProblem } from './EligibilityStep'
import { Notice, Section, StepNav, StepTitle, type StepProps } from './parts'

const CONSISTENCY_TEXT: Record<ConsistencyCode, { text: UiKey; fix: UiKey }> = {
  name_mismatch: { text: 'consistency.name_mismatch', fix: 'consistency.name_mismatch_fix' },
  name_variation: { text: 'consistency.name_variation', fix: 'consistency.name_variation_fix' },
  dob_mismatch: { text: 'consistency.dob_mismatch', fix: 'consistency.dob_mismatch_fix' },
  state_mismatch: { text: 'consistency.state_mismatch', fix: 'consistency.state_mismatch_fix' },
}

/** A difference between documents in words, with what to do about it. The names are document labels from the kit. */
export function consistencyText(t: Translate, kit: ApplyKit, issue: ConsistencyIssue): { text: string; fix: string } {
  const label = (key: string) => (kit.documents.find((d) => d.key === key)?.label ?? '').slice(0, 60)
  const [a, b = ''] = issue.docKeys.map(label)
  const keys = CONSISTENCY_TEXT[issue.code]
  return { text: t(keys.text, { a, b }), fix: t(keys.fix) }
}

const LEVEL_TEXT: Record<ReadinessResponse['level'], { title: UiKey; tone: 'good' | 'warn' | 'bad' }> = {
  ready: { title: 'review.level_ready', tone: 'good' },
  almost: { title: 'review.level_almost', tone: 'warn' },
  not_ready: { title: 'review.level_not_ready', tone: 'warn' },
  not_eligible: { title: 'review.level_not_eligible', tone: 'bad' },
}

const KIND_TITLE: Record<ReadinessIssue['kind'], UiKey> = {
  eligibility: 'review.kind_eligibility',
  profile: 'review.kind_profile',
  document: 'review.kind_document',
  question: 'review.kind_question',
  declaration: 'review.kind_declaration',
}
const KINDS = Object.keys(KIND_TITLE) as ReadinessIssue['kind'][]

export function IssueLine({ text, fix, t }: { text: string; fix: string; t: Translate }) {
  return (
    <li className="bg-[#FFFBEB] border border-[#FDE68A] rounded-[6px] px-2.5 py-2">
      <div className="text-[12.5px] font-bold text-[#92400E] break-words">{text}</div>
      <div className="text-[12px] text-[#57534E] mt-0.5">
        <span className="font-semibold">{t('review.how_to_fix')}</span> {fix}
      </div>
    </li>
  )
}

/** Step 5: do the documents agree with each other, is the person likely eligible, and what is still open. */
export function ReviewStep({ kit, t, state, readiness }: StepProps) {
  const report = checkConsistency(kit, state.common, state.scheme)
  const data = readiness.data
  const comparedAny = report.compared.names > 1 || report.compared.dates > 1 || (report.compared.states > 0 && !!state.common.facts.state)

  return (
    <div className="space-y-3">
      <StepTitle title={t('review.title')} intro={t('review.intro')} />
      <ReadinessProblem readiness={readiness} t={t} />

      {data && (
        <Section>
          <div className="flex items-center gap-3" data-testid="readiness-score" data-score={data.score} data-level={data.level}>
            <div className="flex-shrink-0 size-16 rounded-full border-4 border-[#E8690B] flex items-center justify-center text-[20px] font-extrabold text-[#1C1917] tabular-nums" aria-hidden="true">
              {data.score}
            </div>
            <div>
              <p className="text-[12px] text-[#78716C]">{t('review.score_label', { score: data.score })}</p>
              <p className="text-[15px] font-bold text-[#1C1917]">{t(LEVEL_TEXT[data.level].title)}</p>
            </div>
          </div>
          <dl className="grid grid-cols-3 gap-2 mt-3 text-center">
            {([['review.part_documents', data.breakdown.documents], ['review.part_eligibility', data.breakdown.eligibility], ['review.part_details', data.breakdown.details]] as const).map(([key, value]) => (
              <div key={key} className="bg-[#F4F1EC] rounded-[8px] py-2 px-1">
                <dt className="text-[10.5px] font-bold text-[#78716C]">{t(key)}</dt>
                <dd className="text-[15px] font-bold text-[#1C1917] tabular-nums">{value}%</dd>
              </div>
            ))}
          </dl>
          <p className="text-[11.5px] text-[#78716C] leading-[1.5] mt-2">{t('review.score_note')}</p>
        </Section>
      )}

      <Section title={t('review.consistency_title')}>
        <p className="text-[12px] text-[#78716C] leading-[1.5] mb-2">{t('review.consistency_body')}</p>
        {report.issues.length > 0 ? (
          <ul className="space-y-2" data-testid="consistency-issues">
            {report.issues.map((issue) => (
              <IssueLine key={`${issue.code}-${issue.docKeys.join('-')}`} t={t} {...consistencyText(t, kit, issue)} />
            ))}
          </ul>
        ) : comparedAny ? (
          <Notice tone="good">
            <span className="flex items-center gap-2" data-testid="consistency-ok">
              <CheckCircle2 size={15} aria-hidden="true" />
              {t('review.consistent')}
            </span>
          </Notice>
        ) : (
          <Notice>{t('review.consistency_none')}</Notice>
        )}
      </Section>

      {data &&
        KINDS.map((kind) => {
          const issues = data.issues.filter((i) => i.kind === kind)
          if (!issues.length) return null
          return (
            <Section key={kind} title={t(KIND_TITLE[kind])}>
              <ul className="space-y-2" data-issues={kind}>
                {issues.map((issue) => (
                  <IssueLine key={`${issue.key}-${issue.text}`} t={t} text={issue.text} fix={issue.fix} />
                ))}
              </ul>
            </Section>
          )
        })}
      {data && data.issues.length === 0 && report.issues.length === 0 && <Notice tone="good">{t('review.no_issues')}</Notice>}

      <StepNav t={t} onBack={() => state.goTo('questions')} onNext={() => state.goTo('pack')} nextLabel={t('review.next')} />
    </div>
  )
}
