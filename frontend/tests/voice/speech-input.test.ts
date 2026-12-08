import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

/** Stands in for the browser's SpeechRecognition: the test says what is heard and when a session ends. */
class FakeRecognition {
  static sessions: FakeRecognition[] = []
  lang = ''
  continuous = false
  interimResults = false
  maxAlternatives = 0
  stopped = false
  onresult: ((event: { results: { isFinal: boolean; 0: { transcript: string } }[] }) => void) | null = null
  onerror: ((event: { error: string }) => void) | null = null
  onend: (() => void) | null = null
  start() { FakeRecognition.sessions.push(this) }
  /** The browser ends a session when asked to. */
  stop() { if (!this.stopped) this.end() }
  hear(...transcripts: string[]) {
    this.onresult?.({ results: transcripts.map((transcript) => ({ isFinal: true, 0: { transcript } })) })
  }
  fail(error: string) { this.onerror?.({ error }); this.end() }
  /** The browser ends a session by itself, as it does at a pause. */
  end() { this.stopped = true; this.onend?.() }
}

type SpeechInput = typeof import('@/lib/speech-input')
let input: SpeechInput
const session = (n = FakeRecognition.sessions.length - 1) => FakeRecognition.sessions[n]

function listen(options?: { silenceMs?: number; maxMs?: number }) {
  const calls: string[] = []
  const handle = input.listenInBrowser('hi-IN', {
    onPartial: (text) => calls.push(`partial:${text}`),
    onFinal: (text) => calls.push(`final:${text}`),
    onError: (reason) => calls.push(`error:${reason}`),
    onUnavailable: () => calls.push('unavailable'),
  }, options)
  const outcome = () => calls.filter((call) => !call.startsWith('partial:'))
  return { handle, calls, outcome }
}

beforeEach(async () => {
  FakeRecognition.sessions = []
  vi.useFakeTimers()
  vi.stubGlobal('window', { webkitSpeechRecognition: FakeRecognition })
  vi.resetModules()
  input = await import('@/lib/speech-input')
})
afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

describe('joinResults', () => {
  it('joins the phrases desktop Chrome gives one by one', () => {
    expect(input.joinResults(['I am a farmer', ' from Maharashtra'])).toBe('I am a farmer from Maharashtra')
  })
  it('does not repeat words when Android Chrome repeats everything said so far in each result', () => {
    expect(input.joinResults(['मैं किसान', 'मैं किसान हूँ', 'मैं किसान हूँ महाराष्ट्र से'])).toBe('मैं किसान हूँ महाराष्ट्र से')
    expect(input.joinResults(['I am', 'I am', 'i am a farmer'])).toBe('i am a farmer')
  })
})

describe('listenInBrowser', () => {
  it('asks the browser for continuous recognition in the chosen language', () => {
    listen()
    expect([session().lang, session().continuous, session().interimResults]).toEqual(['hi-IN', true, true])
  })

  it('keeps listening across a short pause and ends after 2.5 s of silence', () => {
    const { outcome } = listen()
    session().hear('मैं किसान हूँ')
    vi.advanceTimersByTime(2000) // a pause shorter than the limit
    session().hear('मैं किसान हूँ', ' महाराष्ट्र से')
    vi.advanceTimersByTime(2000)
    expect(outcome()).toEqual([])
    vi.advanceTimersByTime(500)
    expect(outcome()).toEqual(['final:मैं किसान हूँ महाराष्ट्र से'])
  })

  it('starts a new session when the browser ends one at a pause, and adds its words', () => {
    const { calls, outcome } = listen()
    session().hear('I am a farmer')
    session().end() // Android Chrome: the session is over at the first pause
    expect(FakeRecognition.sessions).toHaveLength(2)
    expect(outcome()).toEqual([])

    vi.advanceTimersByTime(1500)
    session().hear('from Maharashtra')
    expect(calls.at(-1)).toBe('partial:I am a farmer from Maharashtra')
    vi.advanceTimersByTime(2500)
    expect(outcome()).toEqual(['final:I am a farmer from Maharashtra'])
    expect(FakeRecognition.sessions).toHaveLength(2) // no session is started after the end
  })

  it('ends 2.5 s after the last word even when the new session hears nothing', () => {
    const { outcome } = listen()
    session().hear('pension')
    session().end()
    vi.advanceTimersByTime(2499)
    expect(outcome()).toEqual([])
    vi.advanceTimersByTime(1)
    expect(outcome()).toEqual(['final:pension'])
  })

  it('ends at once on a second tap of the mic', () => {
    const { handle, outcome } = listen()
    session().hear('I am a student')
    handle.stop()
    expect(outcome()).toEqual(['final:I am a student'])
    expect(FakeRecognition.sessions).toHaveLength(1)
  })

  it('ends after 60 seconds however long the user speaks', () => {
    const { outcome } = listen()
    for (let second = 0; second < 58; second += 2) { // a word every 2 s, up to 58 s
      session().hear(`word ${second}`)
      vi.advanceTimersByTime(2000)
    }
    expect(outcome()).toEqual([])
    vi.advanceTimersByTime(2000)
    expect(outcome()).toHaveLength(1)
    expect(outcome()[0]).toMatch(/^final:word/)
  })

  it('reports silence when nothing was heard, without starting again', () => {
    const { outcome } = listen()
    session().fail('no-speech')
    expect(outcome()).toEqual(['error:silence'])
    expect(FakeRecognition.sessions).toHaveLength(1)
  })

  it('reports a refused microphone', () => {
    const { outcome } = listen()
    session().fail('not-allowed')
    expect(outcome()).toEqual(['error:mic'])
  })

  it('hands over to the server when the speech service fails, and keeps what was heard if it fails later', () => {
    const first = listen()
    session().hear('I am a farmer')
    session().fail('network')
    expect(first.outcome()).toEqual(['final:I am a farmer'])
    expect(input.canListenInBrowser()).toBe(true)

    const second = listen()
    session().fail('network')
    expect(second.outcome()).toEqual(['unavailable'])
    expect(input.canListenInBrowser()).toBe(false)
  })

  it('calls exactly one ending, once', () => {
    const { handle, outcome } = listen()
    session().hear('hello')
    handle.stop()
    handle.stop()
    vi.advanceTimersByTime(120_000)
    expect(outcome()).toEqual(['final:hello'])
  })
})

describe('addFollowUp', () => {
  it('adds a reply to what the user said before', () => {
    expect(input.addFollowUp('मुझे पेंशन चाहिए', 'मैं गुजरात से हूँ')).toBe('मुझे पेंशन चाहिए. मैं गुजरात से हूँ')
    expect(input.addFollowUp('I am a farmer.', ' my income is 2 lakh ')).toBe('I am a farmer. my income is 2 lakh')
  })
  it('is the reply alone when nothing was said before', () => {
    expect(input.addFollowUp('', 'Maharashtra')).toBe('Maharashtra')
  })
})

describe('nothingUnderstood', () => {
  const empty = { gender: null, age: null, state: null, occupations: [], caste: null, bpl: null, annual_income: null, disability: null }
  it('is true when no detail about the person was read', () => {
    expect(input.nothingUnderstood(empty)).toBe(true)
    expect(input.nothingUnderstood({ ...empty, bpl: false, disability: false })).toBe(true)
    expect(input.nothingUnderstood(undefined)).toBe(true)
  })
  it('is false as soon as one detail is known', () => {
    expect(input.nothingUnderstood({ ...empty, state: 'Gujarat' })).toBe(false)
    expect(input.nothingUnderstood({ ...empty, occupations: ['farmer'] })).toBe(false)
    expect(input.nothingUnderstood({ ...empty, annual_income: 0 })).toBe(false)
  })
})
