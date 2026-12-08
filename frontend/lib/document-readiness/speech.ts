import type { DocLang } from '@/lib/document-readiness/types'
import { speak, stopSpeaking } from '@/lib/speech-player'

/** Reads a result aloud, replacing whatever was being spoken. Used by the "Listen" buttons. */
export function speakText(text: string, lang: DocLang): void {
  stopSpeaking()
  void speak(text, lang, { force: true })
}

export function stopSpeech(): void {
  stopSpeaking()
}
