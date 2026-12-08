'use client'

import type { ReactNode } from 'react'
import { ArrowLeft, ArrowRight, Lock, ShieldAlert } from 'lucide-react'
import { Button } from '@/components/ui/button'
import type { ApplyKit, KitField, Sensitivity } from '@/lib/apply/api'
import type { Translate } from '@/lib/apply/ui-strings'
import type { ApplyState } from '@/lib/apply/use-apply-state'
import type { Readiness } from '@/lib/apply/use-readiness'
import type { Lang } from '@/lib/strings'
import { cn } from '@/lib/utils'

/** What every step of the flow receives. */
export interface StepProps {
  kit: ApplyKit
  lang: Lang
  t: Translate
  state: ApplyState
  readiness: ReadinessState
}

export type ReadinessState = Readiness

export const PRIMARY = 'bg-[#E8690B] text-white hover:bg-[#D05B09] font-bold min-h-[44px] h-auto whitespace-normal'
export const OUTLINE = 'border-[1.5px] border-[#E7E0D8] bg-white text-[#57534E] hover:border-[#E8690B] hover:text-[#E8690B] hover:bg-white font-bold min-h-[44px] h-auto whitespace-normal'

export function Section({ title, children, className }: { title?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={cn('bg-white border border-[#E7E0D8] rounded-[10px] p-4', className)}>
      {title && <h3 className="text-[14px] font-bold text-[#1C1917] mb-2">{title}</h3>}
      {children}
    </section>
  )
}

export function StepTitle({ title, intro }: { title: string; intro?: string }) {
  return (
    <div>
      <h2 className="text-[18px] font-bold text-[#1C1917]" style={{ fontFamily: 'var(--font-libre-baskerville)' }} tabIndex={-1} data-step-title>
        {title}
      </h2>
      {intro && <p className="text-[13px] text-[#57534E] leading-[1.6] mt-1">{intro}</p>}
    </div>
  )
}

export function StepNav({ t, onBack, onNext, nextLabel, nextDisabled }: { t: Translate; onBack?: () => void; onNext?: () => void; nextLabel?: string; nextDisabled?: boolean }) {
  return (
    <div className="apply-no-print flex flex-col-reverse sm:flex-row gap-2 sm:justify-between pt-1">
      {onBack ? (
        <Button type="button" variant="outline" className={OUTLINE} onClick={onBack}>
          <ArrowLeft aria-hidden="true" />
          {t('nav.back')}
        </Button>
      ) : (
        <span />
      )}
      {onNext && (
        <Button type="button" className={PRIMARY} onClick={onNext} disabled={nextDisabled} data-testid="apply-next">
          {nextLabel ?? t('nav.continue')}
          <ArrowRight aria-hidden="true" />
        </Button>
      )}
    </div>
  )
}

const SENSITIVITY_TEXT = { personal: 'field.personal', sensitive: 'field.sensitive' } as const

/** Marks a personal or sensitive detail. Nothing is shown for an ordinary one. */
export function SensitivityBadge({ level, t }: { level: Sensitivity; t: Translate }) {
  if (level === 'normal') return null
  const sensitive = level === 'sensitive'
  const Icon = sensitive ? ShieldAlert : Lock
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 text-[10px] font-bold rounded-full border px-2 py-0.5 whitespace-nowrap',
        sensitive ? 'bg-[#FEF2F2] border-[#FECACA] text-[#B91C1C]' : 'bg-[#EFF6FF] border-[#BFDBFE] text-[#1D4ED8]',
      )}
    >
      <Icon size={11} aria-hidden="true" />
      {t(SENSITIVITY_TEXT[level])}
    </span>
  )
}

export function Notice({ tone = 'info', children, role }: { tone?: 'info' | 'good' | 'warn' | 'bad'; children: ReactNode; role?: 'alert' | 'status' }) {
  const tones = {
    info: 'bg-[#F4F1EC] border-[#E7E0D8] text-[#57534E]',
    good: 'bg-[#F0FDF4] border-[#BBF7D0] text-[#15803D]',
    warn: 'bg-[#FFFBEB] border-[#FDE68A] text-[#92400E]',
    bad: 'bg-[#FEF2F2] border-[#FECACA] text-[#B91C1C]',
  }
  return (
    <div role={role} className={cn('border rounded-[8px] px-3 py-2.5 text-[12.5px] leading-[1.6]', tones[tone])}>
      {children}
    </div>
  )
}

const INPUT = 'w-full border-[1.5px] border-[#E7E0D8] bg-white rounded-[8px] px-3 py-2.5 text-[#1C1917] outline-none focus:border-[#E8690B] disabled:bg-[#F4F1EC] disabled:text-[#A8A29E] min-h-[44px]'

interface FieldInputProps {
  field: KitField
  value: string
  skipped: boolean
  t: Translate
  onChange: (value: string) => void
  onSkip: (skip: boolean) => void
}

/** One question from the kit: its label, why it is asked, how sensitive it is, and the answer. */
export function FieldInput({ field, value, skipped, t, onChange, onSkip }: FieldInputProps) {
  const id = `apply-field-${field.key}`
  const whyId = `${id}-why`
  const common = { id, disabled: skipped, 'aria-describedby': whyId, className: INPUT, style: { fontSize: 16 } }
  return (
    <div className="space-y-1.5" data-field={field.key}>
      <div className="flex items-start justify-between gap-2">
        <label htmlFor={field.type === 'yesno' ? undefined : id} id={`${id}-label`} className="text-[13px] font-bold text-[#1C1917]">
          {field.label}
        </label>
        <SensitivityBadge level={field.sensitivity} t={t} />
      </div>
      <p id={whyId} className="text-[11.5px] text-[#78716C] leading-[1.5]">
        <span className="font-semibold">{t('field.why')}</span> {field.why}
      </p>
      {field.type === 'select' && (
        <select {...common} value={value} onChange={(e) => onChange(e.target.value)}>
          <option value="">{t('field.choose')}</option>
          {field.options.map((o) => (
            <option key={o.value} value={o.value}>{o.label}</option>
          ))}
        </select>
      )}
      {field.type === 'yesno' && (
        <div role="radiogroup" aria-labelledby={`${id}-label`} aria-describedby={whyId} className="flex gap-2">
          {field.options.map((o) => (
            <button
              key={o.value}
              type="button"
              role="radio"
              aria-checked={value === o.value}
              disabled={skipped}
              onClick={() => onChange(o.value)}
              className={cn(
                'flex-1 rounded-[8px] border-[1.5px] px-3 py-2.5 text-[13px] font-bold min-h-[44px] disabled:opacity-50',
                value === o.value ? 'border-[#E8690B] bg-[#FFF8F1] text-[#C2570A]' : 'border-[#E7E0D8] bg-white text-[#57534E]',
              )}
            >
              {o.label}
            </button>
          ))}
        </div>
      )}
      {field.type === 'number' && (
        <input {...common} type="number" inputMode="decimal" min={0} value={value} onChange={(e) => onChange(e.target.value)} />
      )}
      {field.type === 'date' && <input {...common} type="date" value={value} onChange={(e) => onChange(e.target.value)} />}
      {field.type === 'text' && <input {...common} type="text" autoComplete="off" maxLength={120} value={value} onChange={(e) => onChange(e.target.value)} />}
      {field.can_skip && (
        <label className="flex items-center gap-2 text-[12px] text-[#57534E] min-h-[32px] w-fit cursor-pointer">
          <input type="checkbox" checked={skipped} onChange={(e) => onSkip(e.target.checked)} className="size-4 accent-[#E8690B]" />
          {t('field.prefer_not')}
        </label>
      )}
    </div>
  )
}
