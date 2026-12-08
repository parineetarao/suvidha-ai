/**
 * Shared by the end-to-end tests: a recorder of everything a page sends or logs, the synthetic
 * documents, and the steps of the preparation flow.
 */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { expect, type APIRequestContext, type Locator, type Page } from '@playwright/test'
import english from '../lib/apply/ui-strings.en.json'
import { GENERATED } from './global-setup'

export const API = 'http://127.0.0.1:8018/api/v1'

interface Fixture {
  file: string
  id: string | null
  name: string | null
  fields: Record<string, string>
  lines: string[]
}
export const manifest = (): Record<string, Fixture> => JSON.parse(readFileSync(join(GENERATED, 'manifest.json'), 'utf8'))

/** The synthetic document to upload for a document type, if there is one. */
const FIXTURE_FOR: Record<string, string> = { education_certificate: 'marksheet' }
const fixtureFor = (type: string) => manifest()[FIXTURE_FOR[type] ?? type]

export const AADHAAR_LIKE = /\b\d{4}\s?\d{4}\s?\d{4}\b/
/** Paths of our API that the preparation pages may call. Anything else is a leak. */
const ALLOWED_API = [/^\/api\/v1\/schemes\/[^/]+\/apply-kit$/, /^\/api\/v1\/schemes\/[^/]+\/readiness$/, /^\/api\/v1\/schemes\/ui-strings$/, /^\/api\/v1\/csc\/in-area$/]
/** Fields of a synthetic document that are personal and are never an input of the readiness check. */
const PRIVATE_FIELDS = ['date_of_birth', 'ifsc', 'bank_name', 'survey_number', 'land_area', 'issue_date']

export interface Recording {
  requests: { url: string; method: string; body: string }[]
  console: string[]
  /** Every address the page itself was at. */
  pageUrls: string[]
  /** Text typed into the flow that must stay on the device. */
  typed: string[]
}

export function record(page: Page): Recording {
  const rec: Recording = { requests: [], console: [], pageUrls: [], typed: [] }
  page.on('request', (r) => rec.requests.push({ url: r.url(), method: r.method(), body: r.postData() ?? '' }))
  page.on('console', (m) => rec.console.push(m.text()))
  page.on('pageerror', (e) => rec.console.push(String(e)))
  page.on('framenavigated', (f) => {
    if (f === page.mainFrame()) rec.pageUrls.push(f.url())
  })
  return rec
}

/** Everything on the synthetic documents that would identify their holder; with `text`, also every printed line. */
function documentSecrets(text = true): string[] {
  const out = new Set<string>(['Test User'])
  for (const doc of Object.values(manifest())) {
    if (doc.id) out.add(doc.id)
    if (doc.name) out.add(doc.name)
    for (const key of PRIVATE_FIELDS) if (doc.fields[key]) out.add(doc.fields[key])
    // The printed lines stand for the OCR text. Short ones ("Male") say nothing by themselves.
    if (text) for (const line of doc.lines) if (line.length >= 14) out.add(line)
  }
  return [...out]
}

function findSecrets(text: string, secrets: string[]): string[] {
  const hay = text.toLowerCase()
  return secrets.filter((s) => hay.includes(s.toLowerCase()))
}

export async function kitOf(request: APIRequestContext, code: string) {
  const res = await request.get(`${API}/schemes/${code}/apply-kit?lang=en`)
  expect(res.ok()).toBe(true)
  return res.json()
}

/** The privacy rules, checked against everything recorded so far. */
export async function expectNothingLeaked(page: Page, rec: Recording, kit: { needs: string[]; documents: { key: string }[]; scheme_questions: { key: string }[]; declarations: { key: string }[] }) {
  const secrets = [...documentSecrets(), ...rec.typed]

  for (const r of rec.requests) {
    const url = new URL(r.url)
    if (url.protocol === 'data:' || url.protocol === 'blob:') continue
    const sent = `${decodeURIComponent(r.url)}\n${r.body}`
    expect(['localhost', '127.0.0.1'], `request to another origin: ${r.url}`).toContain(url.hostname)
    expect(sent, `ID-like number in a request to ${url.pathname}`).not.toMatch(AADHAAR_LIKE)
    expect(findSecrets(sent, secrets), `personal data in a request to ${url.pathname}`).toEqual([])
    expect(url.pathname, 'analytics on a preparation page').not.toContain('_vercel')
    if (url.port === '8018') expect(ALLOWED_API.some((p) => p.test(url.pathname)), `unexpected API call: ${r.method} ${url.pathname}`).toBe(true)
    if (url.pathname.endsWith('/ui-strings')) expect(Object.keys(JSON.parse(r.body))).toEqual(['language'])
    if (url.pathname.endsWith('/apply-kit')) expect([...url.searchParams.keys()]).toEqual(['lang'])
  }

  // The readiness request is the only one about the user, and holds only what the kit allows.
  const readiness = rec.requests.filter((r) => r.url.endsWith('/readiness'))
  expect(readiness.length).toBeGreaterThan(0)
  for (const r of readiness) {
    const body = JSON.parse(r.body)
    expect(Object.keys(body).sort()).toEqual(['answered', 'confirmations', 'documents', 'language', 'profile'])
    expect(Object.keys(body.profile).filter((k) => !kit.needs.includes(k))).toEqual([])
    expect(Object.keys(body.documents).sort()).toEqual(kit.documents.map((d) => d.key).sort())
    for (const score of Object.values(body.documents)) {
      expect(typeof score).toBe('number')
      expect(score as number).toBeGreaterThanOrEqual(0)
      expect(score as number).toBeLessThanOrEqual(100)
    }
    expect((body.answered as string[]).filter((k) => !kit.scheme_questions.some((q) => q.key === k))).toEqual([])
    expect(Object.keys(body.confirmations).filter((k) => !kit.declarations.some((d) => d.key === k))).toEqual([])
    for (const value of Object.values(body.confirmations)) expect(typeof value).toBe('boolean')
  }

  for (const line of rec.console) {
    expect(line, 'ID-like number in the console').not.toMatch(AADHAAR_LIKE)
    expect(findSecrets(line, secrets), 'personal data in the console').toEqual([])
  }

  for (const url of rec.pageUrls) {
    const { search, hash } = new URL(url)
    expect(search + hash, `the address gained a query or hash: ${url}`).toBe('')
  }

  const stored = await page.evaluate(() => ({ session: JSON.stringify({ ...sessionStorage }), localKeys: Object.keys(localStorage), local: JSON.stringify({ ...localStorage }) }))
  const ids = Object.values(manifest()).flatMap((d) => (d.id ? [d.id] : []))
  for (const [name, text] of [['sessionStorage', stored.session], ['localStorage', stored.local]] as const) {
    expect(text, `ID-like number in ${name}`).not.toMatch(AADHAAR_LIKE)
    expect(findSecrets(text, ids), `full ID number in ${name}`).toEqual([])
    expect(text, `image in ${name}`).not.toMatch(/data:image|blob:|base64/i)
  }
  // The printed lines of the documents (their text) are not stored either.
  const lines = Object.values(manifest()).flatMap((d) => d.lines.filter((l) => l.length >= 14 && !Object.values(d.fields).includes(l)))
  expect(findSecrets(stored.session, lines)).toEqual([])
  // localStorage holds the language, the cached interface texts and the opt-in tracker: nothing else.
  expect(stored.localKeys.filter((k) => k !== 'suvidha.language' && k !== 'suvidha.apply.tracker' && !k.startsWith('suvidha.apply.ui.'))).toEqual([])
  // (The cached interface texts may share a generic phrase with a document heading, so lines are not compared here.)
  expect(findSecrets(stored.local, documentSecrets(false))).toEqual([])
}

/** A raw key such as "consent.title" must never be what the user reads. */
export async function expectNoRawKeys(page: Page) {
  const text = await page.locator('body').innerText()
  expect(Object.keys(english).filter((key) => text.includes(key))).toEqual([])
}

export const flow = (page: Page) => page.getByTestId('apply-flow')
export const next = (page: Page) => page.getByTestId('apply-next').click()

export async function open(page: Page, code: string, lang = 'en-IN') {
  await page.addInitScript((l) => window.localStorage.setItem('suvidha.language', l), lang)
  const res = await page.goto(`/apply/${code}`)
  await expect(flow(page)).toHaveAttribute('data-step', 'consent')
  await expect(page.getByTestId('consent-accept')).toBeVisible()
  return res
}

/** Scans every document there is a synthetic image for, confirms each suggestion, and ticks the rest. */
export async function doDocuments(page: Page): Promise<{ scanned: string[]; missing: string[] }> {
  const scanned: string[] = []
  const missing: string[] = []
  const items = page.locator('li[data-doc]')
  const count = await items.count()
  for (let i = 0; i < count; i++) {
    const li = items.nth(i)
    const key = (await li.getAttribute('data-doc'))!
    const type = (await li.getAttribute('data-doc-type'))!
    const fixture = (await li.getAttribute('data-scannable')) === 'true' ? fixtureFor(type) : undefined
    if (fixture) {
      await li.locator('[data-action=scan]').click()
      await li.locator(`#apply-${key}-upload`).setInputFiles(join(GENERATED, fixture.file))
      await li.getByRole('button', { name: 'Check document' }).click()
      await expect(li).toHaveAttribute('data-status', 'scanned', { timeout: 180_000 })
      // Use what is new; keep what an earlier document already gave when this one says something else.
      const open = li.locator('[data-suggestion][data-choice=open]')
      while ((await open.count()) > 0) {
        const suggestion = open.first()
        const differs = (await suggestion.getAttribute('data-differs')) === 'true'
        await suggestion.getByRole('button', { name: differs ? "Don't use" : 'Use this' }).click()
      }
      scanned.push(key)
    } else if (i % 3 === 2) {
      await li.locator('[data-action=missing]').click()
      await expect(li).toHaveAttribute('data-status', 'missing')
      await expect(li.getByText('Where to get it:')).toBeVisible()
      missing.push(key)
    } else {
      await li.locator('[data-action=have]').click()
      await expect(li).toHaveAttribute('data-status', 'have')
    }
  }
  return { scanned, missing }
}

const PREFERRED: Record<string, string> = { state: 'Maharashtra', gender: 'female', category: 'ST', occupation_group: 'farmer' }
const NUMBERS: Record<string, string> = { age: '67', annual_income: '183000', disability_percentage: '45', loan_amount_needed: '73519', last_exam_percentage: '87.45' }

/** Answers every question on the page that has no answer yet. Returns what it typed, to check that it stays on the device. */
export async function fillFields(scope: Locator): Promise<string[]> {
  const typed: string[] = []
  const fields = scope.locator('[data-field]')
  const count = await fields.count()
  for (let i = 0; i < count; i++) {
    const field = fields.nth(i)
    const key = (await field.getAttribute('data-field'))!
    const select = field.locator('select')
    if (await select.count()) {
      if (await select.inputValue()) continue
      const values = await select.locator('option').evaluateAll((options) => options.map((o) => (o as HTMLOptionElement).value).filter(Boolean))
      await select.selectOption(values.includes(PREFERRED[key]) ? PREFERRED[key] : values[Math.min(1, values.length - 1)])
      continue
    }
    const radios = field.getByRole('radio')
    if (await radios.count()) {
      if ((await field.locator('[role=radio][aria-checked=true]').count()) === 0) await radios.first().click()
      continue
    }
    const input = field.locator('input:not([type=checkbox])')
    if (await input.inputValue()) continue
    const type = await input.getAttribute('type')
    const value = type === 'number' ? NUMBERS[key] ?? '7' : type === 'date' ? '2026-03-14' : `Zebra Quartz ${key}`
    await input.fill(value)
    if (value.length >= 5) typed.push(value)
  }
  return typed
}
