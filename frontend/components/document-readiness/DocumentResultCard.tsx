'use client'

import { useState } from 'react'
import { AlertTriangle, Check, CheckCircle2, HelpCircle, Pencil, Volume2, X, XCircle } from 'lucide-react'
import type { DocLang, DocumentReadinessResult, ExtractedField, FieldKey, IdKey, MaskedId, ReadinessStatus } from '@/lib/document-readiness/types'
import { displayId, DOCUMENT_REGISTRY, documentLabel } from '@/lib/document-readiness/document-registry'
import { nameField } from '@/lib/document-readiness/field-extraction'
import { DR, drt, drtf } from '@/lib/document-readiness/translations'
import { speakText } from '@/lib/document-readiness/speech'

interface DocumentResultCardProps {
  lang: DocLang
  result: DocumentReadinessResult
  compact?: boolean
  onNameCorrected: (name: string) => void
  onFieldCorrected: (key: FieldKey, value: string) => void
}

function statusVisual(status: ReadinessStatus) {
  switch (status) {
    case 'ready':
      return { Icon: CheckCircle2, bg: '#F0FDF4', border: '#BBF7D0', color: '#15803D' }
    case 'warning':
      return { Icon: AlertTriangle, bg: '#FFFBEB', border: '#FDE68A', color: '#B45309' }
    case 'error':
      return { Icon: XCircle, bg: '#FEF2F2', border: '#FECACA', color: '#DC2626' }
    default:
      return { Icon: HelpCircle, bg: '#F4F1EC', border: '#E7E0D8', color: '#78716C' }
  }
}

const LEVEL_TEXT = {
  valid: DR.result.checksumValid,
  format_only: DR.result.formatLooksValid,
  invalid: DR.result.needsAnotherLook,
  unreadable: DR.result.needsAnotherLook,
}

const HEADING = 'text-[10px] uppercase font-bold text-[#78716C] tracking-wide mb-1.5'

export function DocumentResultCard({ lang, result, compact, onNameCorrected, onFieldCorrected }: DocumentResultCardProps) {
  const { Icon, bg, border, color } = statusVisual(result.status)
  const subject = result.detectedType ?? result.documentType
  const isWrong = result.typeMatch === 'mismatch'
  const nameKey = nameField(subject)
  // Ticks for the format or name of a wrong document would look like progress.
  const checks = result.checks.filter((c) => !isWrong || c.key === 'readable' || c.key === 'type')
  const ids = Object.entries(result.ids) as [IdKey, MaskedId][]
  const otherFields = (Object.entries(result.fields) as [FieldKey, ExtractedField][]).filter(([key]) => key !== nameKey)

  const sentence =
    isWrong && result.detectedType
      ? drtf(DR.result.looksLike, lang, { detected: documentLabel(result.detectedType, lang), expected: documentLabel(result.documentType, lang) })
      : drt(
          result.status === 'ready' ? DR.result.sentenceReady : result.status === 'unclear' ? DR.result.sentenceUnclear : DR.result.sentenceWarning,
          lang,
        )
  const spoken = [sentence, ...result.issues.slice(0, 2).map((i) => drt(DR.issues[i.code].fix, lang))].join(' ')
  const confidence = { high: DR.full.confidenceHigh, medium: DR.full.confidenceMedium, low: DR.full.confidenceLow }[result.confidence]

  return (
    <div className="rounded-[10px] border overflow-hidden" style={{ borderColor: border }}>
      {result.isDemo && (
        <div className="bg-[#7C3AED] text-white text-[11px] font-bold tracking-wide text-center py-1.5">{drt(DR.common.demoLabel, lang)}</div>
      )}
      <div className="flex items-start gap-2.5 p-3.5" style={{ background: bg }} aria-live="polite">
        <Icon size={20} style={{ color }} className="flex-shrink-0 mt-0.5" aria-hidden="true" />
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-[13px] font-bold" style={{ color }}>{drt(DR.status[result.status], lang)}</span>
            <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-white/70 border" style={{ borderColor: border, color }}>
              {result.score}/100
            </span>
            {!compact && (
              <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-white/70 border" style={{ borderColor: border, color }}>
                {drt(DR.full.confidence, lang)}: {drt(confidence, lang)}
              </span>
            )}
          </div>
          <p className={`text-[12px] leading-[1.6] mt-1 text-[#1C1917] ${isWrong ? 'font-semibold' : ''}`}>{sentence}</p>
        </div>
        <button
          type="button"
          onClick={() => speakText(spoken, lang)}
          className="flex-shrink-0 flex items-center gap-1 text-[10px] font-bold rounded-full px-2.5 py-1.5 border bg-white hover:opacity-80 transition-opacity"
          style={{ borderColor: border, color }}
        >
          <Volume2 size={13} aria-hidden="true" />
          {drt(DR.common.listen, lang)}
        </button>
      </div>

      <div className="p-3.5 bg-white space-y-3">
        <ul className="flex flex-wrap gap-1.5">
          {checks.map(({ key, passed }) => (
            <li
              key={key}
              className={`flex items-center gap-1 text-[11px] font-semibold rounded-full border px-2 py-1 ${passed ? 'bg-[#F0FDF4] border-[#BBF7D0] text-[#15803D]' : 'bg-[#FEF2F2] border-[#FECACA] text-[#B91C1C]'}`}
            >
              {passed ? <Check size={12} aria-label="✓" /> : <X size={12} aria-label="✗" />}
              {drt(DR.checks[key], lang)}
            </li>
          ))}
        </ul>

        {ids.map(([key, id]) => (
          <div key={key} className="flex items-center justify-between gap-2 flex-wrap bg-[#F4F1EC] rounded-[6px] px-2.5 py-2">
            <span className="text-[13px] font-semibold text-[#1C1917] tabular-nums">{displayId(key, id.last4)}</span>
            <span className={`text-[11px] font-bold ${id.valid ? 'text-[#15803D]' : 'text-[#B45309]'}`}>{drt(LEVEL_TEXT[id.level], lang)}</span>
          </div>
        ))}

        {nameKey && !isWrong && result.status !== 'unclear' && (
          <NameEditor key={result.completedAt} lang={lang} name={result.extractedName} onSave={onNameCorrected} />
        )}

        {!compact && !isWrong && otherFields.length > 0 && (
          <div>
            <div className={HEADING}>{drt(DR.full.extractedFields, lang)}</div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {otherFields.map(([key, field]) => (
                <label key={`${result.completedAt}-${key}`} className="block bg-[#F4F1EC] rounded-[6px] px-2 py-1.5">
                  <span className="block text-[10px] font-bold text-[#78716C]">{drt(DR.fields[key], lang)}</span>
                  <input
                    type="text"
                    defaultValue={field.value}
                    onBlur={(e) => {
                      const value = e.target.value.trim()
                      if (value !== field.value) onFieldCorrected(key, value)
                    }}
                    className="w-full bg-transparent text-[13px] font-semibold text-[#1C1917] outline-none border-b border-[#D6D0C7] focus:border-[#E8690B]"
                  />
                </label>
              ))}
            </div>
          </div>
        )}

        {result.issues.length > 0 && (
          <div className="space-y-1.5">
            {!compact && <div className={HEADING}>{drt(DR.full.issuesAndSuggestions, lang)}</div>}
            {result.issues.slice(0, compact ? 2 : undefined).map(({ code }) => (
              <div key={code} className="bg-[#FFFBEB] border border-[#FDE68A] rounded-[6px] px-2.5 py-2">
                <div className="text-[12px] font-bold text-[#92400E]">{drt(DR.issues[code].message, lang)}</div>
                <div className="text-[11px] text-[#57534E] mt-0.5">{drt(DR.issues[code].fix, lang)}</div>
              </div>
            ))}
          </div>
        )}

        {result.quality.length > 0 && (
          <div>
            <div className={HEADING}>{drt(DR.result.tipsTitle, lang)}</div>
            <ul className="list-disc pl-4 space-y-0.5">
              {result.quality.map((code) => (
                <li key={code} className="text-[11px] text-[#57534E] leading-[1.5]">{drt(DR.quality[code], lang)}</li>
              ))}
            </ul>
          </div>
        )}

        {!compact && result.extractedText && (
          <details>
            <summary className="text-[11px] font-bold text-[#57534E] cursor-pointer select-none">{drt(DR.common.whatWasRead, lang)}</summary>
            <div className="mt-1.5 text-[10px] text-[#78716C] leading-[1.6] whitespace-pre-wrap bg-[#F4F1EC] rounded-[6px] p-2 max-h-[160px] overflow-y-auto">
              {result.extractedText}
            </div>
          </details>
        )}

        <p className="text-[10.5px] text-[#78716C] leading-[1.5]">{drt(DR.localChecks[DOCUMENT_REGISTRY[subject].localCheck], lang)}</p>
      </div>
    </div>
  )
}

function NameEditor({ lang, name, onSave }: { lang: DocLang; name?: string; onSave: (name: string) => void }) {
  const [draft, setDraft] = useState<string | null>(null)

  return (
    <div>
      <div className={HEADING}>{drt(DR.common.nameReadFromDocument, lang)}</div>
      {draft !== null ? (
        <div className="flex gap-2">
          <input
            type="text"
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            aria-label={drt(DR.common.correctName, lang)}
            className="flex-1 min-w-0 border-[1.5px] border-[#E7E0D8] rounded-[6px] px-2.5 py-2 text-[#1C1917] outline-none focus:border-[#E8690B]"
            style={{ fontSize: 16 }}
          />
          <button
            type="button"
            onClick={() => {
              if (draft.trim()) onSave(draft.trim())
              setDraft(null)
            }}
            className="rounded-[6px] bg-[#1A6B3C] text-white text-[12px] font-bold px-3 py-2 min-h-[44px]"
          >
            {drt(DR.common.save, lang)}
          </button>
        </div>
      ) : (
        <div className="flex items-center gap-2 flex-wrap">
          <span className="text-[14px] font-semibold text-[#1C1917]">{name || '—'}</span>
          <button type="button" onClick={() => setDraft(name ?? '')} className="flex items-center gap-1 text-[11px] font-bold text-[#1565C0] hover:underline">
            <Pencil size={12} aria-hidden="true" />
            {drt(DR.common.correctName, lang)}
          </button>
        </div>
      )}
    </div>
  )
}
