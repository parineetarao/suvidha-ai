import { expect, test, type Page } from '@playwright/test'
import { join } from 'node:path'

const SHOTS = join(__dirname, '..', '..', 'backend', 'reports', 'task10')

function match(i: number) {
  const n = i + 1
  return {
    scheme_id: `scheme-${n}`,
    name: `Scheme number ${n}`,
    match_score: 95 - i,
    warnings: n % 7 === 0 ? ['Apply before the last date'] : [],
    reasons: [
      { factor: 'status', matched: n % 2 ? 'likely_match' : 'check_eligibility', weight: 0 },
      { factor: 'llm_eligibility', matched: 'Matches your details: occupation (farmer), age. To confirm eligibility we need: annual income.', weight: 95 - i },
      ...(n % 2 ? [] : [{ factor: 'missing_information', matched: 'annual income', weight: 0 }]),
      { factor: 'tier', matched: n <= 12 ? 'built_for_you' : 'likely_relevant', weight: 0 },
    ],
  }
}
const RESULTS = Array.from({ length: 48 }, (_, i) => match(i))

/** Every text sent to be spoken, in order. */
const spoken = (page: Page): { text: string; lang: string }[] => ((page as any).spoken ??= [])

async function mockApi(page: Page, understand: object) {
  // The test browser must stay silent: without this it reads the mock schemes
  // aloud with the Windows voice, through the speakers, even when headless.
  await page.addInitScript(() => Object.defineProperty(window, 'speechSynthesis', { value: undefined }))
  await page.route(/\/api\/v1\/.*/, (r) => r.fulfill({ status: 404, json: {} })) // anything unmocked fails fast
  await page.route(/\/voice\/speak$/, (r) => {
    if (r.request().method() === 'POST') spoken(page).push(r.request().postDataJSON())
    return r.fulfill({ contentType: 'audio/mpeg', body: '' })
  })
  await page.route(/\/schemes\/scheme-\d+\?/, (r) =>
    r.fulfill({ json: { scheme_code: 'x', name: 'x', category: 'Agriculture', benefits: 'Rs 6,000 a year in three instalments. Paid to your bank account.', description: null, documents_required: ['aadhaar'], warning: null } }),
  )
  await page.route(/\/schemes\/understand$/, (r) => r.fulfill({ json: understand }))
  await page.route(/\/schemes\/smart-search$/, (r) => r.fulfill({ json: RESULTS }))
}

async function search(page: Page, text: string, lang = 'en-IN') {
  await page.addInitScript((l) => window.localStorage.setItem('suvidha.language', l), lang)
  await page.goto('/simple')
  const box = page.getByRole('textbox').first()
  await box.fill(text)
  await box.press('Enter')
}

test('48 mocked results: 5, then 10 at a time, in order, at the size of the chat', async ({ page }) => {
  await mockApi(page, { intent: 'search', message: null, profile: {}, chips: [] })
  await search(page, 'I am a 40 year old farmer woman from Maharashtra')

  const cards = page.getByRole('article')
  await expect(page.getByTestId('showing')).toHaveText('Showing 5 of 48')
  await expect(cards).toHaveCount(5)
  await expect(page.getByRole('heading', { name: 'Made for you' })).toBeVisible()
  await expect(cards.first().getByRole('heading', { level: 3 })).toHaveText('Scheme number 1')
  await expect(cards.first().getByText('Rs 6,000 a year in three instalments.')).toBeVisible()
  await page.getByRole('heading', { name: 'Made for you' }).scrollIntoViewIfNeeded()
  await page.evaluate(() => window.scrollTo(0, 0))
  await page.screenshot({ path: join(SHOTS, 'after-first-5.png') })

  // no percentages and no "+50" style weights anywhere on the page
  expect(await page.locator('body').innerText()).not.toMatch(/\d\s*%|\+\d{2}\b/)

  // the cards use the chat's own type sizes (14px messages, 13px input), not larger
  const sizes = await page.getByRole('region').first().evaluate((el) =>
    [...el.querySelectorAll('h2, h3, p, button, span')]
      .filter((e) => [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent?.trim()))
      .map((e) => parseFloat(getComputedStyle(e).fontSize)),
  )
  expect(Math.max(...sizes)).toBeLessThanOrEqual(14)
  const inputSize = await page.getByRole('textbox').first().evaluate((e) => parseFloat(getComputedStyle(e).fontSize))
  expect(Math.abs(Math.max(...sizes) - inputSize)).toBeLessThanOrEqual(1)

  const expected = [15, 25, 35, 45, 48]
  for (const total of expected) {
    await page.getByRole('button', { name: /^Show \d+ more$/ }).click()
    await expect(page.getByTestId('showing')).toHaveText(`Showing ${total} of 48`)
    await expect(cards).toHaveCount(total)
  }
  await expect(page.getByRole('button', { name: /^Show \d+ more$/ })).toHaveCount(0)
  const names = await cards.getByRole('heading', { level: 3 }).allTextContents()
  expect(names).toEqual(RESULTS.map((m) => m.name)) // same order as the API gave
  await cards.last().scrollIntoViewIfNeeded()
  await page.screenshot({ path: join(SHOTS, 'after-all-48.png') })
})

test('Details opens in place and a "We need" chip asks for the detail', async ({ page }) => {
  await mockApi(page, { intent: 'search', message: null, profile: {}, chips: [] })
  await search(page, 'I am a farmer')
  const second = page.getByRole('article').nth(1)
  await second.getByRole('button', { name: 'Details' }).click()
  await expect(second.getByText('Why this scheme')).toBeVisible()
  await second.scrollIntoViewIfNeeded()
  await page.screenshot({ path: join(SHOTS, 'after-details-open.png') })
  await second.getByRole('button', { name: 'We need annual income' }).click()
  await expect(page.getByText('Please type or say: annual income')).toBeVisible()
})

test('a name or greeting shows the needs_details message and no schemes', async ({ page }) => {
  await mockApi(page, { intent: 'needs_details', message: 'Please tell me a little about yourself, for example your age, state or occupation.', profile: {}, chips: [] })
  await search(page, 'hello my name is Rahul')
  await expect(page.getByText('Please tell me a little about yourself')).toBeVisible()
  await expect(page.getByRole('article')).toHaveCount(0)
})

// The languages the picker offers; a saved hidden language falls back to Hindi.
for (const code of ['hi', 'mr', 'en', 'gu']) {
  test(`aloud (${code}): the intro on screen, then the first scheme, and nothing else`, async ({ page }) => {
    await mockApi(page, { intent: 'search', message: null, profile: {}, chips: [] })
    await search(page, 'farmer', `${code}-IN`)
    await expect(page.getByRole('article')).toHaveCount(5)
    await page.waitForTimeout(3000) // past the document-check prompt
    const said = spoken(page).slice(-2)
    expect(said.map((x) => x.lang)).toEqual([code, code])
    await expect(page.getByText(said[0].text, { exact: true })).toBeVisible()
    // the mock's benefit is English: only the English voice reads it
    expect(said[1].text).toBe(code === 'en' ? 'Scheme number 1. Rs 6,000 a year in three instalments.' : 'Scheme number 1')
    expect(spoken(page).filter((x) => /Scheme number/.test(x.text))).toHaveLength(1)
  })
}

test('New search: the greeting is said once, when it is back on screen, and the old answer is not', async ({ page }) => {
  await mockApi(page, { intent: 'search', message: null, profile: {}, chips: [] })
  await search(page, 'farmer')
  await page.getByRole('button', { name: /new search/i }).last().click()
  spoken(page).length = 0
  await page.waitForTimeout(700)
  expect(spoken(page)).toHaveLength(0) // not on screen yet
  await expect.poll(() => spoken(page).length).toBe(1)
  await page.waitForTimeout(1500)
  expect(spoken(page)).toHaveLength(1)
  expect(spoken(page)[0].text).toContain('Hello! I am Suvidha Assistant.')
})

for (const code of ['ta', 'te', 'kn', 'ml', 'bn', 'pa']) {
  test(`aloud (${code}): only the intro line, nothing else`, async ({ page }) => {
    await mockApi(page, { intent: 'search', message: null, profile: {}, chips: [] })
    await search(page, 'farmer', `${code}-IN`)
    await expect(page.getByRole('article')).toHaveCount(5)
    await page.waitForTimeout(3000)
    expect(spoken(page).map((x) => x.lang)).toEqual([code])
    await expect(page.getByText(spoken(page)[0].text, { exact: true })).toBeVisible()
  })
}

test('all 10 languages are in the picker', async ({ page }) => {
  await mockApi(page, { intent: 'search', message: null, profile: {}, chips: [] })
  await page.goto('/simple')
  await expect(page.getByRole('combobox').first().locator('option')).toHaveCount(10)
})
