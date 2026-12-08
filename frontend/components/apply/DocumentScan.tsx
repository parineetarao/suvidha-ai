'use client'

import { useEffect, useRef, useState } from 'react'
import { DocumentResultCard } from '@/components/document-readiness/DocumentResultCard'
import { DocumentUploadCard } from '@/components/document-readiness/DocumentUploadCard'
import { OCRProgress } from '@/components/document-readiness/OCRProgress'
import { analyzeDocument, DocumentError, isPdf, type DocumentErrorCode } from '@/lib/document-readiness/analyze-document'
import { correctField, recheckName } from '@/lib/document-readiness/analyze-text'
import { DR, drt } from '@/lib/document-readiness/translations'
import type { DocumentReadinessResult, DocumentType, OCRStageUpdate } from '@/lib/document-readiness/types'
import type { Lang } from '@/lib/strings'

interface DocumentScanProps {
  lang: Lang
  documentType: DocumentType
  /** The name the user confirmed from an earlier document, to compare this one with. */
  expectedName?: string
  result?: DocumentReadinessResult
  onResult: (result: DocumentReadinessResult | null) => void
  inputIdPrefix: string
}

/**
 * Photo or file -> check on the device -> result. The file and its preview exist only while this
 * component is mounted: the preview address is revoked when the file changes or the component goes.
 */
export function DocumentScan({ lang, documentType, expectedName, result, onResult, inputIdPrefix }: DocumentScanProps) {
  const [file, setFile] = useState<File | null>(null)
  const [previewUrl, setPreviewUrl] = useState<string | null>(null)
  const [isProcessing, setIsProcessing] = useState(false)
  const [stage, setStage] = useState<OCRStageUpdate>({ stageKey: 'preparing_image', progress: 0 })
  const [error, setError] = useState<DocumentErrorCode | null>(null)
  const [password, setPassword] = useState('')
  // Raised whenever the file changes or the component goes away, so a late result is dropped.
  const runRef = useRef(0)

  useEffect(() => () => void runRef.current++, [])

  useEffect(() => {
    if (!file || isPdf(file)) {
      setPreviewUrl(null)
      return
    }
    const url = URL.createObjectURL(file)
    setPreviewUrl(url)
    return () => URL.revokeObjectURL(url)
  }, [file])

  const reset = (nextFile: File | null) => {
    runRef.current++
    setFile(nextFile)
    setError(null)
    setPassword('')
    setIsProcessing(false)
    if (result) onResult(null)
  }

  const runCheck = async (pdfPassword?: string) => {
    if (!file) return
    const run = ++runRef.current
    const isCurrent = () => run === runRef.current
    setIsProcessing(true)
    setError(null)
    setStage({ stageKey: 'preparing_image', progress: 5 })
    try {
      const next = await analyzeDocument(file, documentType, { name: expectedName }, {
        pdfPassword,
        onStage: (update) => {
          if (isCurrent()) setStage(update)
        },
      })
      if (!isCurrent()) return
      setPassword('')
      setFile(null) // the result is enough: the image is not kept once it has been read
      onResult(next)
    } catch (err) {
      if (isCurrent()) setError(err instanceof DocumentError ? err.code : 'ocrFailed')
    } finally {
      if (isCurrent()) setIsProcessing(false)
    }
  }

  const asksPassword = error === 'pdfPasswordNeeded' || error === 'pdfPasswordWrong'

  return (
    <div className="space-y-3">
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
            <button type="button" onClick={() => runCheck()} className="mt-2 text-[11px] font-bold text-white bg-[#DC2626] rounded-[6px] px-3 py-2 min-h-[36px]">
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
            onNameCorrected={(name) => onResult(recheckName(result, expectedName, name))}
            onFieldCorrected={(key, value) => onResult(correctField(result, key, value))}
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
    </div>
  )
}
