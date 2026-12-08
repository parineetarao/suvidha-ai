import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const requests: { text: string; lang: string; signal?: AbortSignal; resolve: (b: Blob) => void; reject: (e: unknown) => void }[] = []
vi.mock('@/lib/tts', () => ({
  synthesizeSpeech: (text: string, lang: string, signal?: AbortSignal) =>
    new Promise<Blob>((resolve, reject) => {
      requests.push({ text, lang, signal, resolve, reject })
    }),
}))

/** Stands in for the browser's Audio: playing starts at once and ends when the test says so. */
class FakeAudio {
  static playing: FakeAudio[] = []
  paused = false
  private listeners: Record<string, () => void> = {}
  constructor(public src: string) {}
  addEventListener(name: string, fn: () => void) { this.listeners[name] = fn }
  play() { FakeAudio.playing.push(this); return Promise.resolve() }
  pause() { this.paused = true }
  end() { this.listeners.ended?.() }
}

const tick = () => new Promise((resolve) => setTimeout(resolve, 0))
type Player = typeof import('@/lib/speech-player')
let player: Player

beforeEach(async () => {
  requests.length = 0
  FakeAudio.playing = []
  vi.stubGlobal('window', {})
  vi.stubGlobal('Audio', FakeAudio)
  let n = 0
  vi.spyOn(URL, 'createObjectURL').mockImplementation(() => `blob:${++n}`)
  vi.spyOn(URL, 'revokeObjectURL').mockImplementation(() => {})
  vi.resetModules()
  player = await import('@/lib/speech-player')
})
afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('speak', () => {
  it('plays lines one after another and downloads the next one ahead of time', async () => {
    void player.speak('first', 'gu-IN')
    void player.speak('second', 'gu-IN')
    expect(requests.map((r) => [r.text, r.lang])).toEqual([['first', 'gu'], ['second', 'gu']])

    requests[0].resolve(new Blob())
    requests[1].resolve(new Blob())
    await tick()
    expect(FakeAudio.playing).toHaveLength(1) // the second waits for the first to end

    FakeAudio.playing[0].end()
    await tick()
    expect(FakeAudio.playing).toHaveLength(2)
  })

  it('downloads a repeated line only once', async () => {
    void player.speak('hello', 'hi-IN')
    void player.speak('hello', 'hi-IN')
    void player.speak('hello', 'mr-IN')
    expect(requests).toHaveLength(2)
  })

  it('is silent while muted, except for a line the user asked for', () => {
    player.setSpeechMuted(true)
    void player.speak('quiet', 'en-IN')
    expect(requests).toHaveLength(0)
    void player.speak('asked for', 'en-IN', { force: true })
    expect(requests).toHaveLength(1)
  })
})

describe('the browser voice, when the server fails', () => {
  async function fallBack(lang: string) {
    const spoken: { lang: string; rate: number; onend?: () => void }[] = []
    vi.stubGlobal('SpeechSynthesisUtterance', class { constructor(public text: string) {} })
    vi.stubGlobal('window', {
      speechSynthesis: { getVoices: () => [{ lang: 'en-US' }, { lang: 'hi-IN' }], speak: (u: (typeof spoken)[0]) => spoken.push(u), cancel: () => {} },
    })
    void player.speak('text', lang)
    requests[0].reject(new Error('502'))
    await tick()
    return spoken
  }
  it('uses a voice of the same language at a normal pace', async () => {
    expect(await fallBack('hi-IN')).toMatchObject([{ lang: 'hi-IN', rate: 0.95 }])
  })
  it('stays silent rather than read Gujarati with an English voice', async () => {
    expect(await fallBack('gu-IN')).toHaveLength(0)
  })
})

describe('stopSpeaking', () => {
  it('stops the line playing, drops the lines waiting and cancels downloads', async () => {
    void player.speak('playing', 'hi-IN')
    void player.speak('waiting', 'hi-IN')
    void player.speak('downloading', 'hi-IN')
    requests[0].resolve(new Blob())
    requests[1].resolve(new Blob())
    await tick()

    player.stopSpeaking()
    expect(FakeAudio.playing[0].paused).toBe(true)
    expect(requests[2].signal?.aborted).toBe(true)
    await tick()
    expect(FakeAudio.playing).toHaveLength(1) // 'waiting' never started
  })

  it('does not play a line whose audio arrives after the stop', async () => {
    void player.speak('late', 'mr-IN')
    player.stopSpeaking()
    requests[0].resolve(new Blob())
    await tick()
    expect(FakeAudio.playing).toHaveLength(0)
  })

  it('downloads a line again when it is repeated right after a stop', async () => {
    void player.speak('again', 'gu-IN')
    player.stopSpeaking()
    void player.speak('again', 'gu-IN')
    expect(requests).toHaveLength(2)
    requests[0].reject(new Error('aborted'))
    requests[1].resolve(new Blob())
    await tick()
    expect(FakeAudio.playing).toHaveLength(1)
  })

  it('cancels lines scheduled for later, and speaking works again afterwards', async () => {
    vi.useFakeTimers()
    player.speakLater('later', 'en-IN', 1000)
    player.stopSpeaking()
    vi.advanceTimersByTime(2000)
    vi.useRealTimers()
    expect(requests).toHaveLength(0)

    void player.speak('next', 'en-IN')
    requests[0].resolve(new Blob())
    await tick()
    expect(FakeAudio.playing).toHaveLength(1)
  })
})
