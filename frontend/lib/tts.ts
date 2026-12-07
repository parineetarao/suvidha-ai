/**
 * Client binding for POST /voice/speak — server-side TTS (gTTS), added
 * because the browser's own window.speechSynthesis only speaks languages
 * that have a voice installed on the LISTENER's OS/browser. On a typical
 * Windows Chrome install that's Hindi/English at best — Tamil, Telugu,
 * Kannada, Malayalam, Bengali, Gujarati, and Punjabi silently produce no
 * audio at all (no matching voice, no error, nothing to debug client-side).
 * Generating the audio server-side means every listener hears the same real
 * audio regardless of what's installed on their machine.
 */

import { apiFetch } from "@/lib/api-client"
import type { VoiceLanguage } from "@/lib/voice"

// /voice/speak requires a logged-in user; apiFetch attaches the session
// token (refreshing it if needed) and throws ApiError on failure.
export async function synthesizeSpeech(text: string, lang: VoiceLanguage): Promise<Blob> {
  const res = await apiFetch("/voice/speak", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, lang }),
  })
  return res.blob()
}
