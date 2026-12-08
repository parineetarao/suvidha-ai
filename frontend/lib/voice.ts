/**
 * Voice input and the app-wide language choice.
 *
 * transcribeAudio binds POST /voice/transcribe (public, rate-limited per IP).
 * See backend/app/api/v1/voice.py and backend/app/schemas/voice.py.
 */

import { apiPostForm } from "@/lib/api-client"
import type { Lang } from "@/lib/strings"

export const SUPPORTED_VOICE_LANGUAGES = ["en", "hi", "mr", "ta", "te", "kn", "ml", "bn", "gu", "pa"] as const
export type VoiceLanguage = (typeof SUPPORTED_VOICE_LANGUAGES)[number]

/** The longest recording the pages make; the server refuses audio over 90 s. */
export const MAX_RECORDING_MS = 60_000

/** Below this the transcript is more likely noise than words: ask the user to speak again. */
export const MIN_TRANSCRIPT_CONFIDENCE = 0.35

export interface TranscribeOut {
  text: string
  language: string
  duration: number
  confidence: number
}

export function transcribeAudio(audio: Blob, lang: VoiceLanguage): Promise<TranscribeOut> {
  const formData = new FormData()
  formData.append("file", audio, "recording.webm")
  formData.append("lang", lang)
  return apiPostForm<TranscribeOut>("/voice/transcribe", formData)
}

/** "hi-IN" or "hi" -> "hi". Unknown codes fall back to Hindi. */
export function toVoiceLanguage(uiLang: string): VoiceLanguage {
  const code = uiLang.split("-")[0] as VoiceLanguage
  return SUPPORTED_VOICE_LANGUAGES.includes(code) ? code : "hi"
}

/**
 * Every UI language the app has text for, in the order the pickers show them.
 * The language pickers on the home page, Simple mode and Full mode all read
 * this one list. To put a language back in the pickers, set `inPicker: true`.
 * A language set to `inPicker: false` stays translated and supported, but is not offered.
 */
export const UI_LANGUAGES: readonly { code: Lang; label: string; inPicker: boolean }[] = [
  { code: "hi-IN", label: "हिंदी", inPicker: true },
  { code: "en-IN", label: "English", inPicker: true },
  { code: "mr-IN", label: "मराठी", inPicker: true },
  { code: "gu-IN", label: "ગુજરાતી", inPicker: true },
  { code: "ta-IN", label: "தமிழ்", inPicker: true },
  { code: "te-IN", label: "తెలుగు", inPicker: true },
  { code: "kn-IN", label: "ಕನ್ನಡ", inPicker: true },
  { code: "ml-IN", label: "മലയാളം", inPicker: true },
  { code: "bn-IN", label: "বাংলা", inPicker: true },
  { code: "pa-IN", label: "ਪੰਜਾਬੀ", inPicker: true },
]

/** The languages a user can pick. */
export const PICKER_LANGUAGES = UI_LANGUAGES.filter((l) => l.inPicker)

/**
 * The language to use for a saved or ?lang= code: the code itself when it is
 * in the pickers, Hindi when it is a language the pickers hide, null when it
 * is not a language of the app at all.
 */
export function toPickerLanguage(code: string | null | undefined): Lang | null {
  const known = UI_LANGUAGES.find((l) => l.code === code)
  if (!known) return null
  return known.inPicker ? known.code : "hi-IN"
}

// The language picked on one page is the language of the next page.
const LANGUAGE_KEY = "suvidha.language"

/** The UI language (e.g. "gu-IN") the user last picked, or null. A hidden language comes back as Hindi. */
export function loadSavedLanguage(): Lang | null {
  try {
    return toPickerLanguage(window.localStorage.getItem(LANGUAGE_KEY))
  } catch {
    return null
  }
}

export function saveLanguage(uiLang: string): void {
  try {
    window.localStorage.setItem(LANGUAGE_KEY, uiLang)
  } catch {
    // private mode: the choice simply lasts for this page only
  }
}
