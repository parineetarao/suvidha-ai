'use client'

import { FileText, RefreshCw, ScanLine, Trash2 } from 'lucide-react'
import type { DocLang } from '@/lib/document-readiness/types'
import { DR, drt } from '@/lib/document-readiness/translations'
import { DocumentCameraModal, FilePickerInput, type FilePickerProps } from './DocumentCameraModal'

interface DocumentUploadCardProps {
  lang: DocLang
  file: File | null
  /** Set for images; a PDF shows its file name instead. */
  previewUrl: string | null
  isProcessing: boolean
  onFileSelected: (file: File) => void
  onRemove: () => void
  onRunCheck: () => void
  onError: FilePickerProps['onError']
  inputIdPrefix: string
}

export function DocumentUploadCard({ lang, file, previewUrl, isProcessing, onFileSelected, onRemove, onRunCheck, onError, inputIdPrefix }: DocumentUploadCardProps) {
  if (!file) {
    return <DocumentCameraModal lang={lang} disabled={isProcessing} inputIdPrefix={inputIdPrefix} onFile={onFileSelected} onError={onError} />
  }

  return (
    <div>
      <div className="relative rounded-[8px] overflow-hidden border border-[#E7E0D8] bg-[#F4F1EC] mb-2">
        {previewUrl ? (
          // eslint-disable-next-line @next/next/no-img-element -- ephemeral in-memory object URL, not an optimizable asset
          <img src={previewUrl} alt="" className="w-full max-h-[220px] object-contain bg-[#1C1917]/5" />
        ) : (
          <div className="flex items-center gap-2 p-4 text-[12px] font-semibold text-[#57534E]">
            <FileText size={20} className="flex-shrink-0" aria-hidden="true" />
            <span className="truncate">{file.name}</span>
          </div>
        )}
      </div>
      <div className="flex flex-col sm:flex-row gap-2">
        <button
          type="button"
          onClick={onRunCheck}
          disabled={isProcessing}
          className="flex-1 flex items-center justify-center gap-2 rounded-[8px] bg-[#E8690B] text-white font-bold text-[13px] py-3 px-3 hover:bg-[#D05B09] transition-colors min-h-[44px] disabled:opacity-60"
        >
          <ScanLine size={17} aria-hidden="true" />
          {isProcessing ? drt(DR.common.checking, lang) : drt(DR.common.checkDocument, lang)}
        </button>
        <label
          htmlFor={`${inputIdPrefix}-replace`}
          className={`flex items-center justify-center gap-2 rounded-[8px] border-[1.5px] border-[#E7E0D8] bg-white text-[#57534E] font-bold text-[13px] py-3 px-3 cursor-pointer hover:border-[#E8690B] hover:text-[#E8690B] transition-colors min-h-[44px] focus-within:ring-2 focus-within:ring-[#E8690B] ${isProcessing ? 'opacity-50 pointer-events-none' : ''}`}
        >
          <RefreshCw size={16} aria-hidden="true" />
          {drt(DR.common.replaceImage, lang)}
          <FilePickerInput
            id={`${inputIdPrefix}-replace`}
            label={drt(DR.common.replaceImage, lang)}
            disabled={isProcessing}
            onFile={onFileSelected}
            onError={onError}
          />
        </label>
        <button
          type="button"
          onClick={onRemove}
          aria-label={drt(DR.a11y.removeImageLabel, lang)}
          className="flex items-center justify-center gap-2 rounded-[8px] border-[1.5px] border-[#FECACA] bg-[#FEF2F2] text-[#DC2626] font-bold text-[13px] py-3 px-3 hover:bg-[#FEE2E2] transition-colors min-h-[44px]"
        >
          <Trash2 size={16} aria-hidden="true" />
          <span className="sm:hidden">{drt(DR.common.removeImage, lang)}</span>
        </button>
      </div>
    </div>
  )
}
