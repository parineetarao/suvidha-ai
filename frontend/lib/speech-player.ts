/**
 * One place that speaks text aloud, for every page.
 *
 * Audio comes from the server (POST /voice/speak) so that every language is
 * heard whatever voices the listener's device has; the browser's own voice is
 * the fallback when the server cannot be reached.
 *
 * Lines are queued and each plays to its end. The audio for a queued line is
 * fetched as soon as it is queued, so speech keeps up with the screen.
 * stopSpeaking() ends everything at once: the line playing, the lines
 * waiting, the downloads in flight and the lines scheduled for later.
 */

import { synthesizeSpeech } from '@/lib/tts'
import { toVoiceLanguage } from '@/lib/voice'

let generation = 0 // raised by stopSpeaking(); work started under an older number is dropped
let muted = false
let queue: Promise<void> = Promise.resolve()
let endCurrent: (() => void) | null = null
const downloads = new Map<string, AbortController>() // by clip key
const timers = new Set<ReturnType<typeof setTimeout>>()

// Greetings and prompts repeat: keep the last few clips.
const CLIP_LIMIT = 40
const clips = new Map<string, Promise<Blob>>()

function fetchClip(text: string, lang: string): Promise<Blob> {
  const key = `${lang}|${text}`
  const cached = clips.get(key)
  if (cached) return cached
  const controller = new AbortController()
  downloads.set(key, controller)
  const clip = synthesizeSpeech(text, toVoiceLanguage(lang), controller.signal).finally(() => {
    if (downloads.get(key) === controller) downloads.delete(key)
  })
  clips.set(key, clip)
  clip.catch(() => {
    if (clips.get(key) === clip) clips.delete(key) // a failed download is tried again next time
  })
  if (clips.size > CLIP_LIMIT) clips.delete(clips.keys().next().value as string)
  return clip
}

function playBlob(blob: Blob): Promise<void> {
  return new Promise((resolve) => {
    const url = URL.createObjectURL(blob)
    const audio = new Audio(url)
    const done = () => {
      if (endCurrent === done) endCurrent = null
      audio.pause()
      URL.revokeObjectURL(url)
      resolve()
    }
    endCurrent = done
    audio.addEventListener('ended', done)
    audio.addEventListener('error', done)
    audio.play().catch(done)
  })
}

function playWithBrowserVoice(text: string, lang: string): Promise<void> {
  const synth = typeof window === 'undefined' ? undefined : window.speechSynthesis
  if (!synth) return Promise.resolve()
  // Without a voice for the language the browser reads the text with another
  // language's voice, which is gibberish: silence is better.
  const voices = synth.getVoices()
  const base = lang.slice(0, 2).toLowerCase()
  const inLanguage = voices.filter((v) => v.lang.toLowerCase().startsWith(base))
  const voice = inLanguage.find((v) => v.lang.replace('_', '-') === lang) ?? inLanguage[0]
  if (voices.length > 0 && !voice) return Promise.resolve()
  return new Promise((resolve) => {
    const utterance = new SpeechSynthesisUtterance(text)
    utterance.lang = lang
    if (voice) utterance.voice = voice
    utterance.rate = 0.95 // close to the pace of the server's audio, in every language
    const done = () => {
      if (endCurrent === done) endCurrent = null
      resolve()
    }
    endCurrent = () => {
      synth.cancel()
      done()
    }
    utterance.onend = done
    utterance.onerror = done
    synth.speak(utterance)
  })
}

async function play(text: string, lang: string, clip: Promise<Blob>, started: number): Promise<void> {
  let blob: Blob | null = null
  try {
    blob = await clip
  } catch {
    blob = null
  }
  if (started !== generation) return
  if (blob) await playBlob(blob)
  else await playWithBrowserVoice(text, lang)
}

/**
 * Speaks `text` after the lines already queued. `lang` is a UI code such as
 * "hi-IN". Does nothing while muted, unless `force` is set (a "Listen" button
 * the user pressed themselves).
 */
export function speak(text: string, lang: string, options: { force?: boolean } = {}): Promise<void> {
  if (typeof window === 'undefined' || !text.trim() || (muted && !options.force)) return Promise.resolve()
  const started = generation
  const clip = fetchClip(text, lang)
  clip.catch(() => {}) // handled in play(); this only keeps the console quiet
  const task = queue.then(() => (started === generation ? play(text, lang, clip, started) : undefined))
  queue = task.catch(() => {})
  return task
}

/** speak() after a delay. stopSpeaking() cancels it. */
export function speakLater(text: string, lang: string, delayMs: number): void {
  const timer = setTimeout(() => {
    timers.delete(timer)
    void speak(text, lang)
  }, delayMs)
  timers.add(timer)
}

/** Stops the line playing and drops everything queued, scheduled or downloading. */
export function stopSpeaking(): void {
  generation += 1
  timers.forEach(clearTimeout)
  timers.clear()
  downloads.forEach((controller, key) => {
    controller.abort()
    clips.delete(key) // the same line may be spoken again right away: it needs a new download
  })
  downloads.clear()
  endCurrent?.()
  if (typeof window !== 'undefined') window.speechSynthesis?.cancel()
  queue = Promise.resolve()
}

/** While muted, speak() is silent. Muting also stops what is playing. */
export function setSpeechMuted(value: boolean): void {
  muted = value
  if (value) stopSpeaking()
}
