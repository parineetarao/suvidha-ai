import type { NameMatchLabel } from './types'

const HONORIFICS = [
  'shri', 'smt', 'mr', 'mrs', 'ms', 'dr', 'kumari', 'sau',
  'श्री', 'श्रीमती', 'सौ', 'कुमारी', 'डॉ',
]

/** Normalize a name for comparison: lowercase, strip punctuation (incl. Devanagari), collapse spaces, drop honorifics. */
export function normalizeName(raw: string): string {
  return raw
    .toLowerCase()
    .normalize('NFC')
    // Latin + Devanagari punctuation (danda, double danda, common marks)
    .replace(/[.,।॥'"()\-_/\\|:;!?]/g, ' ')
    .split(/\s+/)
    .filter((t) => t && !HONORIFICS.includes(t))
    .join(' ')
}

/** Classic Levenshtein edit distance. */
function levenshtein(a: string, b: string): number {
  if (a === b) return 0
  let prev = Array.from({ length: b.length + 1 }, (_, j) => j)
  for (let i = 1; i <= a.length; i++) {
    const curr = [i]
    for (let j = 1; j <= b.length; j++) {
      curr[j] = Math.min(curr[j - 1] + 1, prev[j] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1))
    }
    prev = curr
  }
  return prev[b.length]
}

/** Normalized edit similarity in [0, 1], 1 = identical. */
export function editSimilarity(a: string, b: string): number {
  const maxLen = Math.max(a.length, b.length)
  return maxLen === 0 ? 1 : 1 - levenshtein(a, b) / maxLen
}

/** True when `short` is a single-letter initial that matches the first letter of `full`. */
function isInitialOf(short: string, full: string): boolean {
  return short.length === 1 && full.length > 1 && short[0] === full[0]
}

function tokenOverlapScore(tokensA: string[], tokensB: string[]): number {
  if (tokensA.length === 0 || tokensB.length === 0) return 0
  const poolB = [...tokensB]
  let matched = 0
  for (const t of tokensA) {
    const idx = poolB.findIndex((b) => b === t || isInitialOf(t, b) || isInitialOf(b, t))
    if (idx === -1) continue
    matched++
    poolB.splice(idx, 1)
  }
  return matched / Math.max(tokensA.length, tokensB.length)
}

// --- Devanagari to Latin -----------------------------------------------------------------------

const CONSONANTS: Record<string, string> = {
  क: 'k', ख: 'kh', ग: 'g', घ: 'gh', ङ: 'n', च: 'ch', छ: 'chh', ज: 'j', झ: 'jh', ञ: 'n',
  ट: 't', ठ: 'th', ड: 'd', ढ: 'dh', ण: 'n', त: 't', थ: 'th', द: 'd', ध: 'dh', न: 'n',
  प: 'p', फ: 'ph', ब: 'b', भ: 'bh', म: 'm', य: 'y', र: 'r', ल: 'l', ळ: 'l', व: 'v',
  श: 'sh', ष: 'sh', स: 's', ह: 'h',
}
const VOWELS: Record<string, string> = {
  अ: 'a', आ: 'a', इ: 'i', ई: 'i', उ: 'u', ऊ: 'u', ऋ: 'ri', ए: 'e', ऐ: 'ai', ओ: 'o', औ: 'au', ऑ: 'o', ॲ: 'a', ऍ: 'a',
}
const VOWEL_SIGNS: Record<string, string> = {
  'ा': 'a', 'ि': 'i', 'ी': 'i', 'ु': 'u', 'ू': 'u', 'ृ': 'ri',
  'े': 'e', 'ै': 'ai', 'ो': 'o', 'ौ': 'au', 'ॉ': 'o', 'ॅ': 'a',
}
const VIRAMA = '्'
const NUKTA = '़'

const hasDevanagari = (s: string): boolean => /[ऀ-ॿ]/.test(s)

function transliterateWord(word: string): string {
  // One unit per syllable. "A" marks the unwritten vowel after a bare consonant, which may be silent.
  const units: string[] = []
  const chars = [...word.normalize('NFD')].filter((c) => c !== NUKTA)
  for (let i = 0; i < chars.length; i++) {
    const c = chars[i]
    const next = chars[i + 1]
    if (CONSONANTS[c]) {
      if (next === VIRAMA) units.push(CONSONANTS[c])
      else units.push(CONSONANTS[c] + (VOWEL_SIGNS[next] ?? 'A'))
      if (next === VIRAMA || VOWEL_SIGNS[next]) i++
    } else if (VOWELS[c]) units.push(VOWELS[c])
    else if (c === 'ं' || c === 'ँ') units.push('n')
    else if (/[A-Za-z]/.test(c)) units.push(c)
  }
  const voiced = (u: string | undefined) => !!u && /[aeiouA]$/.test(u)
  return units
    .map((u, i) => {
      if (!u.endsWith('A')) return u
      // Silent at the end of a word (राम = Ram) and before a written vowel (प्रतिभा, आरती = Arti).
      const before = i > 0 && voiced(units[i - 1])
      const after = voiced(units[i + 1]) && !units[i + 1].endsWith('A')
      const silent = units.length > 1 && (i === units.length - 1 || (before && after))
      return u.slice(0, -1) + (silent ? '' : 'a')
    })
    .join('')
}

/** Basic transliteration, good enough to compare names. Latin words are returned unchanged. */
export function transliterateName(name: string): string {
  return name.split(/\s+/).map((w) => (hasDevanagari(w) ? transliterateWord(w) : w)).join(' ')
}

/** Folds spellings that stand for the same sound (Laxmi/Lakshmi, Vishwas/Vishvas, Deepak/Dipak). */
function foldSpelling(name: string): string {
  return name
    .toLowerCase()
    .replace(/x/g, 'ks')
    .replace(/sh/g, 's')
    .replace(/ph/g, 'f')
    .replace(/w/g, 'v')
    .replace(/ee/g, 'i')
    .replace(/oo/g, 'u')
    .replace(/ch+/g, 'c')
    .replace(/([kgjtdb])h/g, '$1')
    .replace(/(.)\1+/g, '$1')
    .replace(/y\b/g, 'i')
    .replace(/(\w)a\b/g, '$1')
}

// --- Comparison --------------------------------------------------------------------------------

export interface NameComparisonResult {
  label: NameMatchLabel
  similarity: number
  usesInitials: boolean
}

/**
 * Compare two names and classify the relationship.
 * Not a legal identity check: a best-effort heuristic to flag likely rejections.
 *
 * When one name is in Devanagari and the other in English, the comparison goes through a rough
 * transliteration. That can confirm a match but is too loose to prove a difference, so a low
 * score returns "insufficient", never "mismatch".
 */
export function compareNames(nameA: string | undefined, nameB: string | undefined): NameComparisonResult {
  let a = normalizeName(nameA ?? '')
  let b = normalizeName(nameB ?? '')
  if (!a || !b) return { label: 'insufficient', similarity: 0, usesInitials: false }

  const crossScript = hasDevanagari(a) !== hasDevanagari(b)
  if (crossScript) {
    a = foldSpelling(transliterateName(a))
    b = foldSpelling(transliterateName(b))
  }
  const tokensA = a.split(' ')
  const tokensB = b.split(' ')
  const similarity = a === b ? 1 : Math.max(tokenOverlapScore(tokensA, tokensB), editSimilarity(a, b))
  const usesInitials = [...tokensA, ...tokensB].some((t) => t.length === 1)

  if (similarity >= (crossScript ? 0.85 : 0.92)) return { label: 'match', similarity, usesInitials }
  if (similarity >= (crossScript ? 0.7 : 0.55)) return { label: 'minor_variation', similarity, usesInitials }
  return { label: crossScript ? 'insufficient' : 'mismatch', similarity, usesInitials }
}
