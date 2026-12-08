// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { PAGE_FIRST, PAGE_NEXT, SchemeResults, orderResults, spokenScheme, type Match } from '@/components/simple/scheme-results'

afterEach(cleanup)

function make(n: number, withTier = true): Match[] {
  return Array.from({ length: n }, (_, i) => ({
    scheme_id: `s${i + 1}`,
    name: `Scheme ${i + 1}`,
    match_score: 90 - i,
    warnings: [],
    reasons: [
      { factor: 'status', matched: i % 2 ? 'check_eligibility' : 'likely_match', weight: 0 },
      { factor: 'llm_eligibility', matched: `Matches your details: age. To confirm eligibility we need: annual income.`, weight: 90 - i },
      ...(i % 3 === 0 ? [{ factor: 'missing_information', matched: 'annual income', weight: 0 }] : []),
      ...(withTier ? [{ factor: 'tier', matched: i < 7 ? 'built_for_you' : 'likely_relevant', weight: 0 }] : []),
    ],
  }))
}

const base = {
  lang: 'en-IN',
  loadBrief: async () => ({ benefit: 'Rs 6,000 a year. More text follows.', category: 'Agriculture' }),
  onListen: vi.fn(),
  onPrepare: vi.fn(),
  onNeed: vi.fn(),
}
const cards = () => screen.getAllByRole('article')

describe('SchemeResults paging', () => {
  it('constants', () => {
    expect([PAGE_FIRST, PAGE_NEXT]).toEqual([5, 10])
  })

  it('shows 5, then +10, then +10, then the end state; no button at the end', () => {
    render(<SchemeResults {...base} results={make(25)} />)
    expect(cards()).toHaveLength(5)
    expect(screen.getByTestId('showing').textContent).toBe('Showing 5 of 25')

    fireEvent.click(screen.getByRole('button', { name: 'Show 10 more' }))
    expect(cards()).toHaveLength(15)
    expect(screen.getByTestId('showing').textContent).toBe('Showing 15 of 25')
    expect(cards()[5].getAttribute('data-index')).toBe('5')

    fireEvent.click(screen.getByRole('button', { name: 'Show 10 more' }))
    expect(cards()).toHaveLength(25)
    expect(screen.getByTestId('showing').textContent).toBe('Showing 25 of 25')
    expect(screen.queryByRole('button', { name: /Show .* more/ })).toBeNull()
  })

  it('the last button says how many are left, and new items keep the same order', () => {
    render(<SchemeResults {...base} results={make(18)} />)
    fireEvent.click(screen.getByRole('button', { name: 'Show 10 more' }))
    expect(screen.getByRole('button', { name: 'Show 3 more' })).toBeTruthy()
    const names = cards().map((c) => within(c).getByRole('heading', { level: 3 }).textContent)
    expect(names).toEqual(orderResults(make(18)).slice(0, 15).map((m) => m.name))
  })

  it('announces additions to screen readers and moves to the first new item', () => {
    const scroll = vi.fn()
    ;(HTMLElement.prototype as any).scrollIntoView = scroll
    render(<SchemeResults {...base} results={make(25)} />)
    const live = screen.getByRole('status')
    expect(live.getAttribute('aria-live')).toBe('polite')
    fireEvent.click(screen.getByRole('button', { name: 'Show 10 more' }))
    expect(live.textContent).toBe('10 more schemes added. Showing 15')
    expect(scroll).toHaveBeenCalledTimes(1)
    expect((scroll.mock.contexts[0] as HTMLElement).getAttribute('data-index')).toBe('5')
    expect(document.activeElement).toBe((scroll.mock.contexts[0] as HTMLElement))
  })

  it('goes back to the first 5 on a new search and on a language change', () => {
    const { rerender } = render(<SchemeResults {...base} results={make(25)} />)
    fireEvent.click(screen.getByRole('button', { name: 'Show 10 more' }))
    expect(cards()).toHaveLength(15)

    rerender(<SchemeResults {...base} results={make(30)} />) // new search = new results
    expect(cards()).toHaveLength(5)
    expect(screen.getByTestId('showing').textContent).toBe('Showing 5 of 30')
    expect(screen.getByRole('status').textContent).toBe('')

    fireEvent.click(screen.getByRole('button', { name: 'Show 10 more' }))
    expect(cards()).toHaveLength(15)
    const same = make(30)
    rerender(<SchemeResults {...base} results={same} lang="hi-IN" />)
    fireEvent.click(screen.getByRole('button', { name: /और दिखाएं/ }))
    expect(cards()).toHaveLength(15)
    rerender(<SchemeResults {...base} results={same} lang="en-IN" />) // language change, same results
    expect(cards()).toHaveLength(5)
  })
})

describe('SchemeResults cards', () => {
  it('has status chips, missing-information chips, tier headings and no numbers', async () => {
    const onNeed = vi.fn()
    render(<SchemeResults {...base} onNeed={onNeed} results={make(10)} />)
    expect(screen.getAllByText('Likely for you').length).toBeGreaterThan(0)
    expect(screen.getAllByText('Check eligibility').length).toBeGreaterThan(0)
    expect(screen.getByRole('heading', { level: 2, name: 'Made for you' })).toBeTruthy()
    fireEvent.click(screen.getAllByRole('button', { name: 'We need annual income' })[0])
    expect(onNeed).toHaveBeenCalledWith('annual income')
    expect(document.body.textContent).not.toMatch(/\d+\s*%|\+\d+/)
    expect(await screen.findAllByText('Rs 6,000 a year.')).toBeTruthy()
  })

  it('has no tier headings when the API gives no tier, and Details opens in place', () => {
    render(<SchemeResults {...base} results={make(3, false)} />)
    expect(screen.queryByRole('heading', { level: 2 })).toBeNull()
    const first = cards()[0]
    fireEvent.click(within(first).getByRole('button', { name: 'Details' }))
    expect(within(first).getByText('Why this scheme')).toBeTruthy()
    expect(within(first).getByRole('button', { name: 'Hide' }).getAttribute('aria-expanded')).toBe('true')
  })

  it('Listen and Prepare call back with the scheme', () => {
    const onListen = vi.fn(), onPrepare = vi.fn()
    render(<SchemeResults {...base} onListen={onListen} onPrepare={onPrepare} results={make(2)} />)
    const first = cards()[0]
    fireEvent.click(within(first).getByRole('button', { name: 'Listen' }))
    expect(onListen).toHaveBeenCalled()
    fireEvent.click(within(first).getByRole('button', { name: 'Prepare' }))
    expect(onPrepare.mock.calls[0][0].scheme_id).toBe('s1')
  })
})

describe('spokenScheme', () => {
  const m = { ...make(1)[0], name: 'પીએમ કિસાન' }
  it('reads the name and the translated line', () => {
    expect(spokenScheme(m, 'દર વર્ષે ₹6,000 મળે છે.', 'gu-IN')).toBe('પીએમ કિસાન. દર વર્ષે ₹6,000 મળે છે.')
  })
  it('leaves out a line that is still in English, except in English', () => {
    expect(spokenScheme(m, 'Rs 20,000 per hectare', 'gu-IN')).toBe('પીએમ કિસાન')
    expect(spokenScheme(m, 'Rs 20,000 per hectare', 'en-IN')).toBe('પીએમ કિસાન. Rs 20,000 per hectare')
  })
})
