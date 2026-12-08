'use client'

import { useState } from 'react'
import { Check, CircleDashed, MapPin, ScanLine, X } from 'lucide-react'
import { Button } from '@/components/ui/button'
import type { KitDocument } from '@/lib/apply/api'
import { docLocationKey } from '@/lib/apply/doc-locations'
import { DETAIL_LABELS, displayValue } from '@/lib/apply/pack'
import { documentType, isScannable, suggestionsFromScan, UNCHECKED_SCORE, type DocState, type FactFromDocument, type Suggestion } from '@/lib/apply/state'
import type { UiKey } from '@/lib/apply/ui-strings'
import { documentLabel } from '@/lib/document-readiness/document-registry'
import { cn } from '@/lib/utils'
import { DocumentScan } from './DocumentScan'
import { Notice, OUTLINE, PRIMARY, StepNav, StepTitle, type StepProps } from './parts'

/** Names for facts a document suggests when this scheme's own profile does not ask for them. */
const FACT_LABELS: Record<FactFromDocument, UiKey> = {
  age: 'fact.age',
  gender: 'fact.gender',
  state: 'fact.state',
  annual_income: 'fact.annual_income',
  category: 'fact.category',
  disability_percentage: 'fact.disability_percentage',
}

const STATUS_STYLE: Record<DocState['status'] | 'todo', { text: UiKey; className: string }> = {
  todo: { text: 'docs.status_todo', className: 'bg-[#F4F1EC] border-[#E7E0D8] text-[#78716C]' },
  scanned: { text: 'docs.status_scanned', className: 'bg-[#F0FDF4] border-[#BBF7D0] text-[#15803D]' },
  have: { text: 'docs.status_have', className: 'bg-[#F0FDF4] border-[#BBF7D0] text-[#15803D]' },
  missing: { text: 'docs.status_missing', className: 'bg-[#FFFBEB] border-[#FDE68A] text-[#92400E]' },
}

function Suggestions({ doc, kit, t, state }: Pick<StepProps, 'kit' | 't' | 'state'> & { doc: KitDocument }) {
  const result = state.results[doc.key]
  const decided = state.scheme.docs[doc.key]?.decided ?? {}
  if (!result) return null
  const suggestions = suggestionsFromScan(kit, doc, result)
  if (!suggestions.length) return null

  /** The name of the detail, the suggested value, and the value it would replace (as the user reads them). */
  const describe = (s: Suggestion) => {
    if (s.target.kind === 'detail') return { label: t(DETAIL_LABELS[s.target.key]), value: s.value, current: state.common.details[s.target.key] }
    const key = s.target.key
    const field = (s.target.kind === 'fact' ? kit.profile_fields : kit.scheme_questions).find((f) => f.key === key)
    const current = s.target.kind === 'fact' ? state.common.facts[key] : state.scheme.answers[key]
    if (field) return { label: field.label, value: displayValue(field, s.value), current: displayValue(field, current) }
    return { label: s.target.kind === 'fact' ? t(FACT_LABELS[s.target.key]) : key, value: s.value, current }
  }

  return (
    <div className="border border-[#BFDBFE] bg-[#EFF6FF] rounded-[8px] p-3" data-testid={`suggestions-${doc.key}`}>
      <p className="text-[12.5px] font-bold text-[#1E3A8A]">{t('docs.suggest_title')}</p>
      <p className="text-[11.5px] text-[#1E40AF] leading-[1.5] mb-2">{t('docs.suggest_body')}</p>
      <ul className="space-y-2">
        {suggestions.map((s) => {
          const { label, value, current } = describe(s)
          const choice = decided[s.id]
          const differs = !!current && current !== value
          return (
            <li key={s.id} className="bg-white border border-[#DBEAFE] rounded-[6px] p-2.5" data-suggestion={s.id} data-choice={choice ?? 'open'} data-differs={differs}>
              <div className="text-[11px] font-bold text-[#78716C]">{label}</div>
              <div className="text-[14px] font-semibold text-[#1C1917] break-words">{value}</div>
              {differs && <div className="text-[11.5px] font-semibold text-[#92400E] break-words">{t('docs.suggest_differs', { value: current })}</div>}
              <div className="flex gap-2 mt-2">
                <Button
                  type="button"
                  size="sm"
                  aria-pressed={choice === 'used'}
                  className={cn('flex-1 min-h-[40px] font-bold', choice === 'used' ? 'bg-[#1A6B3C] hover:bg-[#1A6B3C] text-white' : 'bg-[#E8690B] hover:bg-[#D05B09] text-white')}
                  onClick={() => state.decideSuggestion(doc.key, s, true)}
                >
                  {choice === 'used' && <Check aria-hidden="true" />}
                  {choice === 'used' ? t('docs.suggest_used') : t('docs.suggest_use')}
                </Button>
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  aria-pressed={choice === 'skipped'}
                  className="flex-1 min-h-[40px] font-bold"
                  disabled={choice === 'used'}
                  onClick={() => state.decideSuggestion(doc.key, s, false)}
                >
                  {choice === 'skipped' ? t('docs.suggest_skipped') : t('docs.suggest_skip')}
                </Button>
              </div>
            </li>
          )
        })}
      </ul>
    </div>
  )
}

function DocumentItem({ doc, kit, lang, t, state }: Omit<StepProps, 'readiness'> & { doc: KitDocument }) {
  const type = documentType(doc)
  const scannable = isScannable(doc)
  const stored = state.scheme.docs[doc.key]
  const result = state.results[doc.key]
  const [open, setOpen] = useState(false)
  const status = stored?.status ?? 'todo'
  const style = STATUS_STYLE[status]
  const showScan = scannable && (open || !!result)
  const mark = (next: 'have' | 'missing') => {
    setOpen(false)
    state.setScanResult(doc.key, null)
    state.setDoc(doc.key, { status: next, score: next === 'missing' ? 0 : scannable ? UNCHECKED_SCORE : 100, decided: {} })
  }

  return (
    <li className="bg-white border border-[#E7E0D8] rounded-[10px] p-3.5 space-y-3" data-doc={doc.key} data-doc-type={type} data-scannable={scannable} data-status={status}>
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="text-[13.5px] font-bold text-[#1C1917] leading-[1.4]">{doc.label}</p>
          {type !== 'other' && <p className="text-[11px] text-[#78716C] mt-0.5">{t('docs.checked_as', { type: documentLabel(type, lang) })}</p>}
        </div>
        <span className={cn('flex-shrink-0 text-[10.5px] font-bold rounded-full border px-2 py-0.5', style.className)}>{t(style.text)}</span>
      </div>

      {showScan && (
        <DocumentScan
          key={state.epoch}
          lang={lang}
          documentType={type}
          expectedName={state.common.details.full_name}
          result={result}
          onResult={(next) => state.setScanResult(doc.key, next)}
          inputIdPrefix={`apply-${doc.key}`}
        />
      )}
      {showScan && <Suggestions doc={doc} kit={kit} t={t} state={state} />}

      {status === 'scanned' && !result && stored?.scan && (
        <Notice>
          {t('docs.scan_kept')}
          {Object.values(stored.scan.maskedIds).map((id) => (
            <span key={id} className="block font-semibold tabular-nums">{id}</span>
          ))}
        </Notice>
      )}

      {status === 'missing' && (
        <Notice tone="warn">
          <span className="flex items-start gap-2">
            <MapPin size={15} className="flex-shrink-0 mt-0.5" aria-hidden="true" />
            <span>
              <span className="font-bold">{t('docs.where_title')}</span> {t(docLocationKey(type))}
              <span className="block">{t('docs.missing_note')}</span>
            </span>
          </span>
        </Notice>
      )}
      {status === 'have' && scannable && <p className="text-[11.5px] text-[#78716C]">{t('docs.have_unchecked')}</p>}

      <div className="flex flex-col sm:flex-row gap-2">
        {scannable && !showScan && (
          <Button type="button" className={`${PRIMARY} flex-1`} onClick={() => setOpen(true)} data-action="scan">
            <ScanLine aria-hidden="true" />
            {status === 'scanned' ? t('docs.scan_again') : t('docs.scan')}
          </Button>
        )}
        {status !== 'have' && status !== 'scanned' && (
          <Button type="button" variant="outline" className={`${OUTLINE} flex-1`} onClick={() => mark('have')} data-action="have">
            <Check aria-hidden="true" />
            {scannable ? t('docs.have_skip_check') : t('docs.have')}
          </Button>
        )}
        {status !== 'missing' && (
          <Button type="button" variant="outline" className={`${OUTLINE} flex-1`} onClick={() => mark('missing')} data-action="missing">
            <X aria-hidden="true" />
            {t('docs.missing')}
          </Button>
        )}
      </div>
    </li>
  )
}

/** Step 2: the scheme's checklist. Each document is checked on the device, ticked as held, or marked missing. */
export function DocumentsStep({ kit, lang, t, state }: StepProps) {
  const done = kit.documents.filter((d) => state.scheme.docs[d.key]).length
  return (
    <div className="space-y-3">
      <StepTitle title={t('docs.title')} intro={t('docs.intro')} />
      <Notice tone="good">{t('docs.privacy')}</Notice>
      {kit.documents.length === 0 ? (
        <Notice>{t('docs.none')}</Notice>
      ) : (
        <>
          <p className="flex items-center gap-1.5 text-[12px] font-semibold text-[#57534E]" aria-live="polite">
            <CircleDashed size={14} aria-hidden="true" />
            {t('docs.progress', { done, total: kit.documents.length })}
          </p>
          <ul className="space-y-3">
            {kit.documents.map((doc) => (
              <DocumentItem key={doc.key} doc={doc} kit={kit} lang={lang} t={t} state={state} />
            ))}
          </ul>
        </>
      )}
      <StepNav t={t} onBack={() => state.goTo('eligibility')} onNext={() => state.goTo('profile')} />
    </div>
  )
}
