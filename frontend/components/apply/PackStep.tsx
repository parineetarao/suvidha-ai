'use client'

import { useState } from 'react'
import { Check, Copy, Printer, Volume2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { checkConsistency } from '@/lib/apply/consistency'
import { buildAnswerSheet, type AnswerRow } from '@/lib/apply/pack'
import type { DocState } from '@/lib/apply/state'
import type { UiKey } from '@/lib/apply/ui-strings'
import { speakText } from '@/lib/document-readiness/speech'
import { OUTLINE, PRIMARY, Section, StepNav, StepTitle, type StepProps } from './parts'
import { consistencyText } from './ReviewStep'

const DOC_STATUS: Record<DocState['status'] | 'todo', UiKey> = {
  scanned: 'pack.doc_scanned',
  have: 'pack.doc_have',
  missing: 'pack.doc_missing',
  todo: 'pack.doc_todo',
}

function CopyButton({ value, label, t }: { value: string; label: string; t: StepProps['t'] }) {
  const [copied, setCopied] = useState(false)
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(value)
      setCopied(true)
      setTimeout(() => setCopied(false), 1500)
    } catch {
      // No clipboard access: the value stays on screen to be typed by hand.
    }
  }
  return (
    <button
      type="button"
      onClick={copy}
      aria-label={t('pack.copy_label', { label })}
      className="apply-no-print flex-shrink-0 inline-flex items-center gap-1 text-[11px] font-bold text-[#1565C0] border border-[#BFDBFE] rounded-[6px] px-2.5 min-h-[36px] hover:bg-[#EFF6FF]"
    >
      {copied ? <Check size={13} aria-hidden="true" /> : <Copy size={13} aria-hidden="true" />}
      <span aria-live="polite">{copied ? t('pack.copied') : t('pack.copy')}</span>
    </button>
  )
}

/** Step 6: the pack to carry to the portal or a CSC. Built here, printed from here, sent nowhere. */
export function PackStep({ kit, lang, t, state, readiness }: StepProps) {
  const rows = buildAnswerSheet(kit, state.common, state.scheme)
  const rowLabel = (row: AnswerRow) => ('key' in row.label ? t(row.label.key) : row.label.text)
  const steps = kit.portal_form?.steps.length ? kit.portal_form.steps : kit.steps.length ? kit.steps : [t('pack.step_generic_1'), t('pack.step_generic_2'), t('pack.step_generic_3')]
  const maskedIds = kit.documents.flatMap((doc) => Object.values(state.scheme.docs[doc.key]?.scan?.maskedIds ?? {}).map((id) => ({ doc, id })))
  const tips = [
    ...kit.rejection_risks.map((r) => ({ text: r.risk, fix: r.fix })),
    ...checkConsistency(kit, state.common, state.scheme).issues.map((issue) => consistencyText(t, kit, issue)),
    ...(readiness.data?.issues ?? []).map((issue) => ({ text: issue.text, fix: issue.fix })),
  ]
  const today = new Date().toLocaleDateString(lang, { day: 'numeric', month: 'long', year: 'numeric' })

  return (
    <div className="space-y-3">
      <div className="apply-no-print space-y-3">
        <StepTitle title={t('pack.title')} intro={t('pack.intro')} />
        <Button type="button" className={`${PRIMARY} w-full`} onClick={() => window.print()} data-testid="pack-print">
          <Printer aria-hidden="true" />
          {t('pack.print')}
        </Button>
      </div>

      <article className="apply-pack space-y-3" data-testid="pack">
        <header className="border-2 border-dashed border-[#E8690B] bg-[#FFF8F1] rounded-[10px] p-3.5">
          <p className="text-[13px] font-bold text-[#9A3412]" data-testid="pack-disclaimer">{t('pack.disclaimer')}</p>
          <p className="text-[16px] font-bold text-[#1C1917] mt-1.5" style={{ fontFamily: 'var(--font-libre-baskerville)' }}>{kit.name}</p>
          <p className="text-[11.5px] text-[#78716C]">{t('pack.made_on', { date: today })}</p>
        </header>

        <Section title={t('pack.answers_title')}>
          <p className="text-[12px] text-[#78716C] leading-[1.5] mb-2">{kit.portal_form ? t('pack.answers_official', { portal: kit.portal_form.portal_name }) : t('pack.answers_body')}</p>
          <ul className="divide-y divide-[#E7E0D8]" data-testid="answer-sheet">
            {rows.map((row) => {
              const label = row.officialLabel ?? rowLabel(row)
              return (
                <li key={row.key} className="flex items-center justify-between gap-3 py-2" data-row={row.key}>
                  <div className="min-w-0">
                    <div className="text-[11px] font-bold text-[#78716C]">
                      {label}
                      {row.officialLabel && <span className="font-normal"> ({rowLabel(row)})</span>}
                    </div>
                    <div className={row.value ? 'text-[14px] font-semibold text-[#1C1917] break-words' : 'text-[12.5px] italic text-[#A8A29E]'} data-value>
                      {row.value || t('pack.fill_by_hand')}
                    </div>
                  </div>
                  {row.value && <CopyButton value={row.value} label={label} t={t} />}
                </li>
              )
            })}
            {maskedIds.map(({ doc, id }) => (
              <li key={`${doc.key}-${id}`} className="py-2">
                <div className="text-[11px] font-bold text-[#78716C] break-words">{doc.label.slice(0, 80)}</div>
                <div className="text-[14px] font-semibold text-[#1C1917] tabular-nums">{id}</div>
                <div className="text-[11.5px] text-[#78716C]">{t('pack.id_note')}</div>
              </li>
            ))}
          </ul>
        </Section>

        <Section title={t('pack.docs_title')}>
          <ul className="space-y-1.5" data-testid="pack-documents">
            {kit.documents.map((doc) => {
              const status = state.scheme.docs[doc.key]?.status ?? 'todo'
              return (
                <li key={doc.key} className="flex items-start gap-2 text-[12.5px]">
                  <span className="flex-shrink-0 mt-0.5 size-4 border-[1.5px] border-[#78716C] rounded-[3px] flex items-center justify-center" aria-hidden="true">
                    {(status === 'scanned' || status === 'have') && <Check size={12} />}
                  </span>
                  <span className="min-w-0">
                    <span className="text-[#1C1917] break-words">{doc.label}</span>
                    <span className="block text-[11.5px] font-semibold text-[#78716C]">{t(DOC_STATUS[status])}</span>
                  </span>
                </li>
              )
            })}
          </ul>
        </Section>

        <Section
          title={
            <span className="flex items-center justify-between gap-2">
              {t('pack.steps_title')}
              <Button type="button" variant="outline" size="sm" className={`${OUTLINE} apply-no-print min-h-[36px]`} onClick={() => speakText(steps.join('. '), lang)}>
                <Volume2 aria-hidden="true" />
                {t('pack.listen')}
              </Button>
            </span>
          }
        >
          <ol className="list-decimal pl-5 space-y-1.5 text-[12.5px] text-[#1C1917] leading-[1.6]" data-testid="pack-steps">
            {steps.map((step, i) => (
              <li key={i}>{step}</li>
            ))}
          </ol>
        </Section>

        {(tips.length > 0 || kit.warning) && (
          <Section title={t('pack.tips_title')}>
            {kit.warning && <p className="text-[12.5px] font-semibold text-[#92400E] mb-2">{kit.warning}</p>}
            <ul className="space-y-2 text-[12.5px]" data-testid="pack-tips">
              {tips.map((tip, i) => (
                <li key={i} className="leading-[1.5]">
                  <span className="font-bold text-[#1C1917] break-words">{tip.text}</span>
                  <span className="block text-[#57534E]">{tip.fix}</span>
                </li>
              ))}
            </ul>
          </Section>
        )}

        <p className="text-[11.5px] text-[#78716C] leading-[1.5] px-1">{t('pack.footer')}</p>
      </article>

      <StepNav t={t} onBack={() => state.goTo('review')} onNext={() => state.goTo('handoff')} nextLabel={t('pack.next')} />
    </div>
  )
}
