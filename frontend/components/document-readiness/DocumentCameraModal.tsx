'use client'

import { Camera, Upload } from 'lucide-react'
import type { DocLang } from '@/lib/document-readiness/types'
import { DR, drt } from '@/lib/document-readiness/translations'
import { FILE_ACCEPT, fileProblem, IMAGE_ACCEPT } from '@/lib/document-readiness/analyze-document'

export interface FilePickerProps {
  id: string
  label: string
  disabled?: boolean
  /** Opens the camera on phones. */
  camera?: boolean
  onFile: (file: File) => void
  onError: (code: 'invalidFileType' | 'fileTooLarge') => void
}

export function FilePickerInput({ id, label, disabled, camera, onFile, onError }: FilePickerProps) {
  return (
    <input
      id={id}
      type="file"
      accept={camera ? IMAGE_ACCEPT : FILE_ACCEPT}
      capture={camera ? 'environment' : undefined}
      className="sr-only"
      aria-label={label}
      disabled={disabled}
      onChange={(e) => {
        const file = e.target.files?.[0]
        e.target.value = '' // so the same file can be picked again
        if (!file) return
        const problem = fileProblem(file)
        if (problem) onError(problem)
        else onFile(file)
      }}
    />
  )
}

interface DocumentCameraModalProps extends Pick<FilePickerProps, 'disabled' | 'onFile' | 'onError'> {
  lang: DocLang
  inputIdPrefix: string
}

/** "Take photo" (phone camera) and "Upload" (image or PDF) buttons. */
export function DocumentCameraModal({ lang, disabled, inputIdPrefix, onFile, onError }: DocumentCameraModalProps) {
  const shared = { disabled, onFile, onError }
  const base = `flex-1 flex items-center justify-center gap-2 rounded-[8px] border-[1.5px] font-bold text-[13px] py-3 px-3 cursor-pointer transition-colors min-h-[44px] focus-within:ring-2 focus-within:ring-[#E8690B] ${disabled ? 'opacity-50 pointer-events-none' : ''}`

  return (
    <div className="flex flex-col sm:flex-row gap-2">
      <label htmlFor={`${inputIdPrefix}-camera`} className={`${base} border-[#FED7AA] bg-[#FFF8F1] text-[#C2570A] hover:bg-[#FFEEDC]`}>
        <Camera size={17} aria-hidden="true" />
        {drt(DR.common.takePhoto, lang)}
        <FilePickerInput id={`${inputIdPrefix}-camera`} label={drt(DR.a11y.cameraInputLabel, lang)} camera {...shared} />
      </label>
      <label htmlFor={`${inputIdPrefix}-upload`} className={`${base} border-[#E7E0D8] bg-white text-[#57534E] hover:border-[#E8690B] hover:text-[#E8690B]`}>
        <Upload size={17} aria-hidden="true" />
        {drt(DR.common.uploadFile, lang)}
        <FilePickerInput id={`${inputIdPrefix}-upload`} label={drt(DR.a11y.uploadInputLabel, lang)} {...shared} />
      </label>
    </div>
  )
}
