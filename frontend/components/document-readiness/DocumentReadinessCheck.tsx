'use client'

import { useEffect, useRef, useState } from 'react'
import type { DocLang, DocumentReadinessResult, DocumentType, OCRStageUpdate } from '@/lib/document-readiness/types'
import { DR, drt } from '@/lib/document-readiness/translations'
import { analyzeDocument, DocumentError, isPdf, type DocumentErrorCode } from '@/lib/document-readiness/analyze-document'
import { correctField, recheckName } from '@/lib/document-readiness/analyze-text'
import { buildDemoResult, isDemoUrl, type DemoScenario } from '@/lib/document-readiness/demo-data'
import { DocumentUploadCard } from './DocumentUploadCard'
import { DocumentResultCard } from './DocumentResultCard'
import { OCRProgress } from './OCRProgress'
import { PrivacyNotice } from './PrivacyNotice'
import { DemoScenarioPicker } from './DemoScenarioPicker'

interface DocumentReadinessCheckProps {
  lang: DocLang
  documentType: DocumentType
  displayLabel: string
  expectedProfileName?: string
  onProfileNameProvided?: (name: string) => void
  compact?: boolean
  onResult?: (result: DocumentReadinessResult | null) => void
  initialResult?: DocumentReadinessResult | null
  inputIdPrefix: string
}

export function DocumentReadinessCheck({
  lang,
  documentType,
  displayLabel,
  expectedProfileName,
  onProfileNameProvided,
  compact,
  onResult,
  initialResult,
  inputIdPrefix,
}: DocumentReadinessCheckProps) {
  const [file, setFile] = useState<File | null>(null)
  const [previewUrl, setPreviewUrl] = useState<string | null>(null)
  const [isProcessing, setIsProcessing] = useState(false)
  const [stage, setStage] = useState<OCRStageUpdate>({ stageKey: 'preparing_image', progress: 0 })
  const [result, setResult] = useState<DocumentReadinessResult | null>(initialResult ?? null)
  const [error, setError] = useState<DocumentErrorCode | null>(null)
  const [password, setPassword] = useState('')
  const [nameDraft, setNameDraft] = useState('')
  const [demoEnabled, setDemoEnabled] = useState(false)

  // Raised whenever the file changes or the component goes away, so a late result is dropped.
  const runRef = useRef(0)

  useEffect(() => {
    setDemoEnabled(isDemoUrl(window.location.search))
    return () => {
      runRef.current++
    }
  }, [])

  useEffect(() => {
    if (!file || isPdf(file)) {
      setPreviewUrl(null)
      return
    }
    const url = URL.createObjectURL(file)
    setPreviewUrl(url)
    return () => URL.revokeObjectURL(url)
  }, [file])

  const publish = (next: DocumentReadinessResult | null) => {
    setResult(next)
    onResult?.(next)
  }

  const reset = (nextFile: File | null) => {
    runRef.current++
    setFile(nextFile)
    setError(null)
    setPassword('')
    setIsProcessing(false)
    if (result) publish(null)
  }

  const runCheck = async (pdfPassword?: string) => {
    if (!file) return
    const run = ++runRef.current
    const isCurrent = () => run === runRef.current
    setIsProcessing(true)
    setError(null)
    setStage({ stageKey: 'preparing_image', progress: 5 })
    try {
      const next = await analyzeDocument(
        file,
        documentType,
        { name: expectedProfileName },
        {
          pdfPassword,
          onStage: (update) => {
            if (isCurrent()) setStage(update)
          },
        },
      )
      if (!isCurrent()) return
      setPassword('')
      publish(next)
    } catch (err) {
      if (isCurrent()) setError(err instanceof DocumentError ? err.code : 'ocrFailed')
    } finally {
      if (isCurrent()) setIsProcessing(false)
    }
  }

  const handleProfileName = () => {
    const name = nameDraft.trim()
    if (!name) return
    onProfileNameProvided?.(name)
    if (result) publish(recheckName(result, name))
  }

  const handleDemoPick = (scenario: DemoScenario) => {
    reset(null)
    publish(buildDemoResult(scenario, expectedProfileName))
  }

  const asksPassword = error === 'pdfPasswordNeeded' || error === 'pdfPasswordWrong'

  return (
    <div className="space-y-3">
      {compact && (
        <h3 className="text-[15px] font-bold text-[#1C1917]" style={{ fontFamily: 'var(--font-libre-baskerville)' }}>
          {displayLabel}
        </h3>
      )}

      {!expectedProfileName && (
        <div className="bg-[#FAF7F2] border border-[#E7E0D8] rounded-[8px] p-2.5">
          <label className="text-[11px] font-semibold text-[#57534E] block mb-1.5" htmlFor={`${inputIdPrefix}-name`}>
            {drt(DR.full.noProfileNamePrompt, lang)}
          </label>
          <div className="flex gap-2">
            <input
              id={`${inputIdPrefix}-name`}
              type="text"
              value={nameDraft}
              onChange={(e) => setNameDraft(e.target.value)}
              placeholder={drt(DR.common.yourName, lang)}
              className="flex-1 min-w-0 border-[1.5px] border-[#E7E0D8] rounded-[6px] px-2.5 py-2 outline-none focus:border-[#E8690B]"
              style={{ fontSize: 16 }}
            />
            <button
              type="button"
              onClick={handleProfileName}
              className="rounded-[6px] bg-[#1A6B3C] text-white text-[12px] font-bold px-3 py-2 min-h-[44px]"
            >
              {drt(DR.common.save, lang)}
            </button>
          </div>
        </div>
      )}

      {!result && (
        <DocumentUploadCard
          lang={lang}
          file={file}
          previewUrl={previewUrl}
          isProcessing={isProcessing}
          onFileSelected={reset}
          onRemove={() => reset(null)}
          onRunCheck={() => runCheck(password || undefined)}
          onError={setError}
          inputIdPrefix={inputIdPrefix}
        />
      )}

      {isProcessing && (
        <div className="bg-white border border-[#E7E0D8] rounded-[10px] p-4">
          <OCRProgress lang={lang} stageKey={stage.stageKey} progress={stage.progress} />
        </div>
      )}

      {error && asksPassword && (
        <form
          className="bg-[#FFFBEB] border border-[#FDE68A] rounded-[8px] p-3 space-y-2"
          onSubmit={(e) => {
            e.preventDefault()
            if (password) void runCheck(password)
          }}
        >
          <p className="text-[12px] font-semibold text-[#92400E]" role="alert">{drt(DR.errors[error], lang)}</p>
          <div className="flex gap-2">
            <input
              type="password"
              autoComplete="off"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              aria-label={drt(DR.pdf.password, lang)}
              placeholder={drt(DR.pdf.password, lang)}
              className="flex-1 min-w-0 border-[1.5px] border-[#E7E0D8] bg-white rounded-[6px] px-2.5 py-2 outline-none focus:border-[#E8690B]"
              style={{ fontSize: 16 }}
            />
            <button type="submit" className="rounded-[6px] bg-[#1A6B3C] text-white text-[12px] font-bold px-3 py-2 min-h-[44px]">
              {drt(DR.pdf.open, lang)}
            </button>
          </div>
          <p className="text-[10.5px] text-[#78716C] leading-[1.5]">{drt(DR.pdf.passwordNote, lang)}</p>
        </form>
      )}

      {error && !asksPassword && (
        <div className="bg-[#FEF2F2] border border-[#FECACA] rounded-[8px] p-3" role="alert">
          <p className="text-[12px] text-[#DC2626] leading-[1.5]">{drt(DR.errors[error], lang)}</p>
          {file && (
            <button
              type="button"
              onClick={() => runCheck()}
              className="mt-2 text-[11px] font-bold text-white bg-[#DC2626] rounded-[6px] px-3 py-2 min-h-[36px]"
            >
              {drt(DR.common.retry, lang)}
            </button>
          )}
        </div>
      )}

      {result && (
        <>
          <DocumentResultCard
            lang={lang}
            result={result}
            compact={compact}
            onNameCorrected={(name) => publish(recheckName(result, expectedProfileName, name))}
            onFieldCorrected={(key, value) => publish(correctField(result, key, value))}
          />
          <button
            type="button"
            onClick={() => reset(null)}
            className="w-full rounded-[8px] border-[1.5px] border-[#E7E0D8] bg-white text-[#57534E] font-bold text-[13px] py-2.5 px-3 hover:border-[#E8690B] hover:text-[#E8690B] transition-colors min-h-[44px]"
          >
            {drt(DR.common.retakePhoto, lang)}
          </button>
        </>
      )}

      {demoEnabled && <DemoScenarioPicker lang={lang} documentType={documentType} onPick={handleDemoPick} />}

      <PrivacyNotice lang={lang} variant="privacy" />
    </div>
  )
}
