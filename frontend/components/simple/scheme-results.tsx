'use client'

/**
 * Simple Mode results: a vertical list inside the chat. The first PAGE_FIRST schemes show, then a button adds the
 * next PAGE_NEXT, in the order the API gave (tier first, then confidence). Nothing numeric is shown to the user.
 */
import { useEffect, useId, useLayoutEffect, useMemo, useRef, useState } from 'react'
import {
  Briefcase, ChevronDown, CircleCheck, ClipboardCheck, GraduationCap, HeartPulse, House, Landmark, Sprout,
  TriangleAlert, Users, Volume2,
} from 'lucide-react'
import { fill, resultStrings } from './scheme-strings'

export const PAGE_FIRST = 5
export const PAGE_NEXT = 10

export type Match = {
  scheme_id: string
  name: string
  match_score: number
  reasons: { factor: string; matched: string; weight: number }[]
  warnings: string[]
}
export type Brief = { benefit: string | null; category: string | null }
export type BriefLoader = (schemeId: string) => Promise<Brief | null>

const TIER_RANK: Record<string, number> = { built_for_you: 0, likely_relevant: 1, open_to_all: 2 }

export const factor = (m: Match, name: string): string | undefined => m.reasons.find((r) => r.factor === name)?.matched
export const isLikely = (m: Match) => factor(m, 'status') === 'likely_match'
/** The things the API says it still needs to know, one phrase each ("annual income"). */
export const missingPhrases = (m: Match): string[] =>
  (factor(m, 'missing_information') ?? '').split(',').map((x) => x.trim()).filter(Boolean)
/** One sentence from the matched and missing phrases the API returned; no claim beyond them. */
export const reasonSentence = (m: Match): string => factor(m, 'llm_eligibility') ?? ''

/** Tier first, then confidence, otherwise the API's own order. */
export function orderResults(list: Match[]): Match[] {
  const rank = (m: Match) => TIER_RANK[factor(m, 'tier') ?? ''] ?? 3
  return list
    .map((m, i) => ({ m, i }))
    .sort((a, b) => rank(a.m) - rank(b.m) || b.m.match_score - a.m.match_score || a.i - b.i)
    .map((x) => x.m)
}

export function oneLine(text: string | null | undefined, max = 140): string {
  const t = (text ?? '').replace(/[#*_`>\r\n]+/g, ' ').replace(/\s+/g, ' ').trim()
  if (!t) return ''
  const stop = t.search(/[.।](\s|$)/)
  const first = stop > 12 ? t.slice(0, stop + 1) : t
  return first.length > max ? first.slice(0, max - 1).trimEnd() + '…' : first
}

/**
 * What is read aloud for a scheme: the name and the line under it on the card. A line the API has not translated
 * (mostly Latin letters in another language) is left out, because that language's voice cannot read it clearly;
 * `otherwise` is said in its place.
 */
export function spokenScheme(m: Match, benefit: string | null | undefined, lang: string, otherwise = ''): string {
  const line = oneLine(benefit)
  const latin = line.match(/[a-z]/gi)?.length ?? 0
  const letters = line.match(/\p{L}/gu)?.length ?? 0
  const readable = lang === 'en-IN' || latin * 2 <= letters
  return [m.name, (readable && line) || otherwise].filter(Boolean).join('. ')
}

function categoryIcon(category: string | null | undefined) {
  const c = (category ?? '').toLowerCase()
  if (/agri|farm|kisan|crop/.test(c)) return Sprout
  if (/educ|student|scholar|school/.test(c)) return GraduationCap
  if (/hous|home|awas/.test(c)) return House
  if (/health|medic|ayush/.test(c)) return HeartPulse
  if (/women|girl|child|widow|mahila/.test(c)) return Users
  if (/business|enterprise|msme|skill|employ|loan/.test(c)) return Briefcase
  return Landmark
}

type Props = {
  results: Match[]
  lang: string
  loadBrief: BriefLoader
  onListen: (text: string) => void
  onPrepare: (m: Match) => void
  onNeed: (phrase: string) => void
  warningText?: (w: string) => string
}

export function SchemeResults({ results, lang, loadBrief, onListen, onPrepare, onNeed, warningText }: Props) {
  const s = resultStrings(lang)
  const ordered = useMemo(() => orderResults(results), [results])
  const [shown, setShown] = useState(PAGE_FIRST)
  const [announce, setAnnounce] = useState('')
  const [seen, setSeen] = useState({ results, lang })
  const listRef = useRef<HTMLOListElement | null>(null)
  const scrollTo = useRef<number | null>(null)

  // A new search or a new language starts again from the first page.
  if (seen.results !== results || seen.lang !== lang) {
    setSeen({ results, lang })
    setShown(PAGE_FIRST)
    setAnnounce('')
  }

  const visible = ordered.slice(0, shown)
  const remaining = ordered.length - visible.length
  const hasTier = ordered.some((m) => factor(m, 'tier'))

  function showMore() {
    const next = Math.min(shown + PAGE_NEXT, ordered.length)
    scrollTo.current = shown
    setAnnounce(fill(s.added, { n: next - shown, total: next }))
    setShown(next)
  }

  // Keep the reader at the first new item, not at the bottom of the longer list.
  useLayoutEffect(() => {
    if (scrollTo.current == null) return
    const el = listRef.current?.querySelector<HTMLElement>(`[data-index="${scrollTo.current}"]`)
    scrollTo.current = null
    el?.scrollIntoView?.({ block: 'start' })
    el?.focus?.({ preventScroll: true })
  }, [shown])

  if (ordered.length === 0) {
    return <div className="bg-white rounded-[4px_18px_18px_18px] py-3 px-4 shadow-[0_1px_2px_rgba(0,0,0,0.12)] text-[14px] leading-[1.65] text-[#1C1917] max-w-[65%]">{s.noMatches}</div>
  }

  let lastGroup = ''
  return (
    <section aria-label={s.listItems} className="relative w-full max-w-[420px]">
      <ol ref={listRef} className="flex flex-col gap-2 list-none p-0 m-0">
        {visible.map((m, i) => {
          const group = hasTier ? (factor(m, 'tier') === 'built_for_you' ? 'made' : 'may') : ''
          const heading = group && group !== lastGroup ? (group === 'made' ? s.madeForYou : s.mayApply) : null
          lastGroup = group || lastGroup
          return (
            <li key={m.scheme_id} className="list-none">
              {heading && <h2 className="text-[14px] font-bold text-[#1C1917] px-1 pb-1.5 pt-1">{heading}</h2>}
              <SchemeCard
                match={m}
                index={i}
                lang={lang}
                loadBrief={loadBrief}
                onListen={onListen}
                onPrepare={onPrepare}
                onNeed={onNeed}
                warningText={warningText}
              />
            </li>
          )
        })}
      </ol>
      <p className="text-[12px] text-[#57534E] px-1 pt-2" data-testid="showing">
        {fill(s.showing, { n: visible.length, total: ordered.length })}
      </p>
      {remaining > 0 && (
        <button
          type="button"
          onClick={showMore}
          className="mt-2 w-full min-h-[40px] rounded-[10px] border-[1.5px] border-[#1A6B3C] bg-white text-[#1A6B3C] text-[13px] font-bold px-4 cursor-pointer"
        >
          {fill(s.showMore, { n: Math.min(PAGE_NEXT, remaining) })}
        </button>
      )}
      <div role="status" aria-live="polite" className="sr-only">{announce}</div>
    </section>
  )
}

function SchemeCard({
  match, index, lang, loadBrief, onListen, onPrepare, onNeed, warningText,
}: { match: Match; index: number; lang: string; loadBrief: BriefLoader; onListen: Props['onListen']; onPrepare: Props['onPrepare']; onNeed: Props['onNeed']; warningText?: Props['warningText'] }) {
  const s = resultStrings(lang)
  const [brief, setBrief] = useState<Brief | null>(null)
  const [open, setOpen] = useState(false)
  const panelId = useId()
  const likely = isLikely(match)
  const color = likely ? '#1A6B3C' : '#B45309'
  const Icon = categoryIcon(brief?.category)
  const StatusIcon = likely ? CircleCheck : TriangleAlert
  const benefit = oneLine(brief?.benefit)
  const need = missingPhrases(match)
  const reason = reasonSentence(match)

  useEffect(() => {
    let live = true
    loadBrief(match.scheme_id).then((b) => live && setBrief(b)).catch(() => {})
    return () => { live = false }
  }, [match.scheme_id, lang, loadBrief])

  return (
    <article
      data-index={index}
      tabIndex={-1}
      className="bg-white rounded-xl border-[1.5px] shadow-[0_1px_2px_rgba(0,0,0,0.12)] p-3 flex flex-col gap-2 outline-none focus-visible:ring-2 focus-visible:ring-[#1A6B3C]"
      style={{ borderColor: color }}
    >
      <div className="flex items-start gap-2.5">
        <span className="w-8 h-8 rounded-full flex items-center justify-center shrink-0" style={{ backgroundColor: `${color}1A`, color }} aria-hidden="true">
          <Icon className="w-4 h-4" />
        </span>
        <div className="min-w-0 flex-1">
          <h3 className="text-[14px] font-bold leading-snug text-[#1C1917] break-words">{match.name}</h3>
          {benefit && <p className="text-[13px] text-[#44403C] leading-snug mt-0.5">{benefit}</p>}
        </div>
      </div>

      <span className="self-start inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-[12px] font-bold" style={{ color, backgroundColor: `${color}14`, border: `1.5px solid ${color}` }}>
        <StatusIcon className="w-3.5 h-3.5" aria-hidden="true" />
        {likely ? s.likely : s.check}
      </span>

      {need.length > 0 && (
        <div className="flex flex-wrap gap-1.5">
          {need.map((x) => (
            <button
              key={x}
              type="button"
              onClick={() => onNeed(x)}
              className="min-h-[34px] rounded-full border-[1.5px] border-dashed border-[#B45309] bg-[#FFFBEB] text-[#92400E] text-[12px] font-semibold px-3 cursor-pointer"
            >
              {fill(s.weNeed, { x })}
            </button>
          ))}
        </div>
      )}

      <div className="flex flex-wrap gap-1.5">
        <ActionButton onClick={() => onListen(spokenScheme(match, brief?.benefit, lang, reason))} icon={Volume2} label={s.listen} />
        <ActionButton onClick={() => setOpen((v) => !v)} icon={ChevronDown} label={open ? s.hide : s.details} expanded={open} controls={panelId} />
        <ActionButton onClick={() => onPrepare(match)} icon={ClipboardCheck} label={s.prepare} primary />
      </div>

      {open && (
        <div id={panelId} className="border-t border-[#E7E0D8] pt-2 flex flex-col gap-1.5 text-[13px] text-[#292524] leading-snug">
          {reason && (
            <div>
              <p className="font-bold">{s.why}</p>
              <p>{reason}</p>
            </div>
          )}
          {brief?.benefit && <p>{oneLine(brief.benefit, 400)}</p>}
          {match.warnings.map((w) => (
            <p key={w} className="rounded-lg bg-[#FFFBEB] border border-[#FDE68A] text-[#92400E] px-3 py-2">
              {warningText ? warningText(w) : w}
            </p>
          ))}
        </div>
      )}
    </article>
  )
}

function ActionButton({
  onClick, icon: IconC, label, primary, expanded, controls,
}: { onClick: () => void; icon: typeof Volume2; label: string; primary?: boolean; expanded?: boolean; controls?: string }) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-expanded={expanded}
      aria-controls={expanded ? controls : undefined}
      className={`flex-1 min-w-0 min-h-[36px] inline-flex items-center justify-center gap-1 rounded-[9px] text-[13px] font-bold px-1.5 cursor-pointer whitespace-nowrap border-[1.5px] ${
        primary ? 'bg-[#1A6B3C] text-white border-[#1A6B3C]' : 'bg-white text-[#1A6B3C] border-[#1A6B3C]'
      }`}
    >
      <IconC className="w-4 h-4 shrink-0" aria-hidden="true" />
      <span>{label}</span>
    </button>
  )
}
