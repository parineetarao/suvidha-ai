/**
 * Voice input with the browser's own speech recognition (Chrome, Edge,
 * Safari). It shows the words while the user is still speaking and is fast
 * and accurate for Hindi, English, Marathi and Gujarati; the server model
 * (POST /voice/transcribe) needs about 10 seconds per sentence on a CPU.
 *
 * Pages use this when canListenInBrowser() is true and record for the server
 * otherwise (Firefox, or a browser whose recognition service refuses).
 * The audio goes to the browser vendor's speech service. To keep all audio on
 * our own server, set NEXT_PUBLIC_VOICE_INPUT=server.
 */

import { MAX_RECORDING_MS } from '@/lib/voice'

/** Listening ends after this much silence once something has been heard. */
export const SILENCE_MS = 2500
// A browser that ends every session at once must not be restarted for ever.
const MAX_SESSIONS = 40

interface RecognitionAlternative { transcript: string }
interface RecognitionResult { isFinal: boolean; 0: RecognitionAlternative }
interface Recognition {
  lang: string
  interimResults: boolean
  continuous: boolean
  maxAlternatives: number
  onresult: ((event: { results: ArrayLike<RecognitionResult> }) => void) | null
  onerror: ((event: { error: string }) => void) | null
  onend: (() => void) | null
  start(): void
  stop(): void
}
type RecognitionConstructor = new () => Recognition

function recognitionConstructor(): RecognitionConstructor | undefined {
  if (typeof window === 'undefined') return undefined
  const w = window as unknown as { SpeechRecognition?: RecognitionConstructor; webkitSpeechRecognition?: RecognitionConstructor }
  return w.SpeechRecognition ?? w.webkitSpeechRecognition
}

// Set once the browser's speech service has refused: the server is used from then on.
let refused = false

export function canListenInBrowser(): boolean {
  return !refused && process.env.NEXT_PUBLIC_VOICE_INPUT !== 'server' && recognitionConstructor() !== undefined
}

/**
 * The text of one recognition session, from the transcripts of its results.
 * Desktop Chrome gives one result per phrase. Android Chrome, in continuous
 * mode, repeats in each result everything said so far, so a result that
 * starts with the text before it replaces that text.
 */
export function joinResults(transcripts: string[]): string {
  let text = ''
  for (const transcript of transcripts) {
    const part = transcript.trim()
    if (!part) continue
    if (!text || part.toLowerCase().startsWith(text.toLowerCase())) text = part
    else text = `${text} ${part}`
  }
  return text
}

/** A reply to "tell me your state, income…" added to what the user said before it. */
export function addFollowUp(saidBefore: string, reply: string): string {
  const before = saidBefore.trim()
  const answer = reply.trim()
  if (!before || !answer) return before || answer
  return /[.!?।,]$/.test(before) ? `${before} ${answer}` : `${before}. ${answer}`
}

/** True when the search understood nothing about the person: no age, state, work, income, category or gender. */
export function nothingUnderstood(profile: {
  gender: string | null
  age: number | null
  state: string | null
  occupations: string[]
  caste: string | null
  bpl: boolean | null
  annual_income: number | null
  disability: boolean | null
} | null | undefined): boolean {
  if (!profile) return true
  return !profile.gender && profile.age == null && !profile.state && profile.occupations.length === 0
    && !profile.caste && !profile.bpl && profile.annual_income == null && !profile.disability
}

export interface ListenHandlers {
  /** Everything heard so far, while the user is still speaking. */
  onPartial(text: string): void
  /** Everything the user said, once listening has ended. */
  onFinal(text: string): void
  /** 'silence': nothing was heard. 'mic': no microphone, or permission refused. */
  onError(reason: 'silence' | 'mic'): void
  /** The browser cannot recognise speech after all: record for the server instead. */
  onUnavailable(): void
}

/**
 * Listens in `uiLang` (e.g. "gu-IN") across short pauses. Listening ends
 * after `silenceMs` without a new word, after `maxMs`, or when stop() is
 * called; exactly one of onFinal, onError and onUnavailable is then called.
 *
 * The browser may end a session at the first pause (Android Chrome does, even
 * in continuous mode). A new session is then started and its words are added,
 * until one of the three endings above.
 */
export function listenInBrowser(
  uiLang: string,
  handlers: ListenHandlers,
  options: { silenceMs?: number; maxMs?: number } = {},
): { stop(): void } {
  const Constructor = recognitionConstructor()
  if (!Constructor) {
    queueMicrotask(handlers.onUnavailable)
    return { stop() {} }
  }
  const silenceMs = options.silenceMs ?? SILENCE_MS

  let earlier = '' // from the sessions that have ended
  let current = '' // from the session that is running
  let failure: 'silence' | 'mic' | 'unavailable' | null = null
  let ending = false // silence, the time limit or stop(): do not start another session
  let settled = false
  let sessions = 0
  let recognition: Recognition | null = null
  let silenceTimer: ReturnType<typeof setTimeout> | undefined

  const heard = () => (earlier && current ? `${earlier} ${current}` : earlier || current)
  const end = () => {
    ending = true
    try {
      recognition?.stop()
    } catch {
      // not running: onend has been or will be called
    }
  }
  const maxTimer = setTimeout(end, options.maxMs ?? MAX_RECORDING_MS)

  const settle = () => {
    if (settled) return
    settled = true
    clearTimeout(maxTimer)
    clearTimeout(silenceTimer)
    const text = heard()
    if (text) handlers.onFinal(text)
    else if (failure === 'unavailable') {
      refused = true
      handlers.onUnavailable()
    } else handlers.onError(failure === 'mic' ? 'mic' : 'silence')
  }

  const startSession = (): boolean => {
    const session = new Constructor()
    session.lang = uiLang
    session.interimResults = true
    session.continuous = true
    session.maxAlternatives = 1
    session.onresult = (event) => {
      if (session !== recognition) return
      const transcripts: string[] = []
      for (let i = 0; i < event.results.length; i++) transcripts.push(event.results[i][0].transcript)
      current = joinResults(transcripts)
      const text = heard()
      if (!text) return
      handlers.onPartial(text)
      clearTimeout(silenceTimer)
      if (!ending) silenceTimer = setTimeout(end, silenceMs)
    }
    session.onerror = (event) => {
      if (event.error === 'no-speech') failure = 'silence'
      else if (event.error === 'not-allowed' || event.error === 'audio-capture') failure = 'mic'
      else if (event.error !== 'aborted') failure = 'unavailable' // network, service-not-allowed, language-not-supported
    }
    session.onend = () => {
      if (session !== recognition) return
      earlier = heard()
      current = ''
      // Ended by the browser at a pause, with words heard and no error: keep listening.
      if (!ending && !failure && earlier && sessions < MAX_SESSIONS && startSession()) return
      settle()
    }
    try {
      session.start()
    } catch {
      return false
    }
    recognition = session
    sessions += 1
    return true
  }

  if (!startSession()) {
    clearTimeout(maxTimer)
    settled = true
    refused = true
    queueMicrotask(handlers.onUnavailable)
  }
  return { stop: end }
}
