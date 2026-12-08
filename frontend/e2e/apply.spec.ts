/**
 * The application-preparation flow from consent to handoff, for six schemes, with synthetic
 * documents and the real backend (LLM off). Every run is also a privacy test: everything the page
 * sends, logs and stores is recorded and checked.
 */
import { expect, test } from '@playwright/test'
import { doDocuments, expectNoRawKeys, expectNothingLeaked, fillFields, flow, kitOf, manifest, next, open, record } from './helpers'

const SCHEMES = ['mmlby', 'pmkisan', 'post-st', 'igoapsm', 'pmmvy', 'pm_mudra']

for (const code of SCHEMES) {
  test(`full run: ${code}`, async ({ page, request }) => {
    const kit = await kitOf(request, code)
    const rec = record(page)
    await open(page, code)

    // 0. Consent
    await expect(page.getByText('UIDAI')).toBeVisible()
    await expect(page.getByText('Google Gemini and Groq')).toBeVisible()
    await expect(page.getByTestId('never-sent').locator('li')).toHaveCount(kit.privacy.never_sent.length)
    await expect(page.getByTestId('sent-list').locator('li')).toHaveCount(2 + kit.needs.length)
    await expect(page.getByTestId('clear-data')).toBeVisible()
    await expectNoRawKeys(page)
    expect(await page.evaluate(() => sessionStorage.length), 'nothing is stored before consent').toBe(0)
    await page.getByTestId('consent-accept').click()

    // 1. Eligibility
    await expect(flow(page)).toHaveAttribute('data-step', 'eligibility')
    await expect(page.getByTestId('eligibility-status')).toBeVisible()
    await expectNoRawKeys(page)
    await next(page)

    // 2. Documents
    await expect(flow(page)).toHaveAttribute('data-step', 'documents')
    await expect(page.locator('li[data-doc]')).toHaveCount(kit.documents.length)
    const { scanned } = await doDocuments(page)
    expect(scanned.length, 'at least one document was scanned').toBeGreaterThan(0)
    await expect(page.getByTestId('clear-data')).toBeVisible()
    await expectNoRawKeys(page)
    await next(page)

    // 3. Profile: exactly the fields of the kit
    await expect(flow(page)).toHaveAttribute('data-step', 'profile')
    await expect(page.locator('[data-field]')).toHaveCount(kit.profile_fields.length)
    await fillFields(page.locator('main'))
    await expectNoRawKeys(page)
    await next(page)

    // 4. Scheme questions and declarations
    await expect(flow(page)).toHaveAttribute('data-step', 'questions')
    await expect(page.locator('[data-field]')).toHaveCount(kit.scheme_questions.length)
    rec.typed.push(...(await fillFields(page.locator('main'))))
    for (const box of await page.locator('[data-declaration]').all()) await box.check()
    await expectNoRawKeys(page)
    await next(page)

    // 5. Review
    await expect(flow(page)).toHaveAttribute('data-step', 'review')
    const score = page.getByTestId('readiness-score')
    await expect(score).toBeVisible()
    expect(Number(await score.getAttribute('data-score'))).toBeGreaterThan(0)
    await expect(page.getByText('Do your documents agree?')).toBeVisible()
    await expect(page.locator('[data-issues=question]')).toHaveCount(0)
    await expect(page.locator('[data-issues=declaration]')).toHaveCount(0)
    await expectNoRawKeys(page)
    await next(page)

    // 6. Pack
    await expect(flow(page)).toHaveAttribute('data-step', 'pack')
    await expect(page.getByTestId('pack-disclaimer')).toContainText('not an official form and not a submission')
    await expect(page.getByTestId('pack-documents').locator('li')).toHaveCount(kit.documents.length)
    expect(await page.getByTestId('pack-steps').locator('li').count()).toBeGreaterThan(0)
    const sheet = page.getByTestId('answer-sheet')
    if (kit.documents.some((d: { doc_type: string }) => d.doc_type === 'aadhaar')) {
      // Confirmed from the scanned Aadhaar, and shown with a copy button.
      await expect(sheet.locator('[data-row=full_name] [data-value]')).toHaveText('Test User')
      await expect(sheet.locator('[data-row=date_of_birth] [data-value]')).toHaveText(manifest().aadhaar.fields.date_of_birth)
      await expect(sheet.locator('[data-row=full_name]').getByRole('button')).toBeVisible()
      await expect(sheet).toContainText(manifest().aadhaar.id!.slice(-4))
    }
    await expect(sheet).not.toContainText(/\d{4}\s?\d{4}\s?\d{4}/)
    await page.evaluate(() => {
      window.print = () => document.body.setAttribute('data-printed', 'yes')
    })
    await page.getByTestId('pack-print').click()
    await expect(page.locator('body')).toHaveAttribute('data-printed', 'yes')
    await page.emulateMedia({ media: 'print' })
    await expect(page.getByTestId('pack-disclaimer')).toBeVisible()
    await expect(page.getByTestId('pack-print')).toBeHidden()
    await expect(page.getByTestId('clear-data')).toBeHidden()
    await expect(page.getByTestId('apply-next')).toBeHidden()
    await page.emulateMedia({ media: 'screen' })
    await expectNoRawKeys(page)
    await next(page)

    // 7. Handoff
    await expect(flow(page)).toHaveAttribute('data-step', 'handoff')
    const official = page.getByTestId('open-official-portal')
    if (kit.portal.url) {
      await expect(page.getByTestId('portal-host')).toHaveText(kit.portal.host)
      await expect(official).toHaveAttribute('href', kit.portal.url)
      await expect(official).toHaveAttribute('rel', 'noopener noreferrer')
      await expect(official).toHaveAttribute('referrerpolicy', 'no-referrer')
      await expect(page.getByText('Look-alike sites')).toBeVisible()
    } else {
      await expect(official).toHaveCount(0)
      await expect(page.getByTestId('open-myscheme')).toHaveAttribute('href', kit.portal.myscheme_url)
      await expect(page.getByTestId('open-myscheme')).toHaveAttribute('referrerpolicy', 'no-referrer')
    }
    // A centre by place, not by location.
    await page.getByTestId('csc-state').selectOption('Maharashtra')
    await page.getByTestId('csc-district').fill('Mumbai')
    await page.getByTestId('csc-search').click()
    await expect(page.getByTestId('csc-results')).toHaveAttribute('data-status', 'done')
    // The opt-in note of the application.
    const reference = 'ACK-TEST-7731'
    rec.typed.push(reference)
    await page.getByTestId('tracker-status').selectOption('submitted')
    await page.getByTestId('tracker-reference').fill(reference)
    await page.getByTestId('tracker-save').click()
    await expect(page.getByTestId('tracker-entries').locator('li')).toHaveCount(1)
    await expect(page.getByTestId('tracker-entries')).toContainText(reference)
    await expectNoRawKeys(page)

    await expectNothingLeaked(page, rec, kit)

    // "Clear my data" is on the last step too, and empties everything.
    await page.getByTestId('clear-data').click()
    await page.getByTestId('clear-tracker-too').check()
    await page.getByTestId('clear-confirm').click()
    await expect(flow(page)).toHaveAttribute('data-step', 'consent')
    expect(await page.evaluate(() => sessionStorage.length)).toBe(0)
    expect(await page.evaluate(() => localStorage.getItem('suvidha.apply.tracker'))).toBeNull()
    await expectNothingLeaked(page, rec, kit)
  })
}

test('the official-portal link is absent when the backend gives no government address, present with its host otherwise', async ({ page, request }) => {
  const mmlby = await kitOf(request, 'mmlby')
  expect(mmlby.portal.url, 'mmlby has no confirmed government address').toBeNull()
  for (const [code, host] of [['mmlby', null], ['pmkisan', 'pmkisan.gov.in']] as const) {
    await open(page, code)
    await page.getByTestId('consent-accept').click()
    await page.getByRole('button', { name: /Step 8 of 8/ }).click()
    await expect(flow(page)).toHaveAttribute('data-step', 'handoff')
    if (host) {
      await expect(page.getByTestId('portal-host')).toHaveText(host)
      await expect(page.getByTestId('open-official-portal')).toHaveAttribute('href', `https://${host}`)
      await expect(page.getByTestId('open-official-portal')).toHaveAttribute('target', '_blank')
    } else {
      await expect(page.getByTestId('no-official-portal')).toBeVisible()
      await expect(page.getByTestId('open-official-portal')).toHaveCount(0)
      await expect(page.getByTestId('portal-host')).toHaveCount(0)
      await expect(page.locator('a[href*="amazonaws"], a[href*="s3."]')).toHaveCount(0)
    }
  }
})

test('says "you may not be eligible" with the reason before asking for documents, and lets the user continue', async ({ page }) => {
  // What a search page hands over: through sessionStorage, never through the address.
  await page.addInitScript(() => {
    if (sessionStorage.getItem('suvidha.apply.active')) return
    sessionStorage.setItem('suvidha.apply.search-profile', JSON.stringify({ gender: 'male', state: 'Maharashtra', age: '30' }))
    sessionStorage.setItem('suvidha.apply.active', String(Date.now()))
  })
  const rec = record(page)
  await open(page, 'mmlby')
  await page.getByTestId('consent-accept').click()
  await expect(page.getByTestId('eligibility-facts')).toContainText('Male')
  await expect(page.getByTestId('eligibility-status')).toHaveAttribute('data-status', 'not_eligible')
  await expect(page.getByTestId('eligibility-status')).toContainText('only for female applicants')
  await expect(page.getByTestId('apply-next')).toHaveText(/Continue anyway/)
  expect(rec.pageUrls.every((url) => !/[?#]/.test(url))).toBe(true)
  await next(page)
  await expect(flow(page)).toHaveAttribute('data-step', 'documents')
  // The profile step is prefilled from the search.
  await next(page)
  await expect(page.locator('[data-field=gender] select')).toHaveValue('male')
  await expect(page.locator('[data-field=state] select')).toHaveValue('Maharashtra')
})

test('"prefer not to say" keeps a detail out of the request, and a second scheme starts prefilled', async ({ page }) => {
  const rec = record(page)
  await open(page, 'igoapsm')
  await page.getByTestId('consent-accept').click()
  await page.getByRole('button', { name: /Step 4 of 8/ }).click()
  await page.locator('[data-field=state] select').selectOption('Maharashtra')
  await page.locator('[data-field=age] input[type=number]').fill('67')
  await page.locator('[data-field=is_bpl]').getByRole('radio').first().click()
  await page.locator('[data-field=is_bpl]').getByLabel('Prefer not to say').check()
  await page.getByRole('button', { name: /Step 6 of 8/ }).click()
  await expect(page.getByTestId('readiness-score')).toBeVisible()
  const last = JSON.parse(rec.requests.filter((r) => r.url.endsWith('/readiness')).at(-1)!.body)
  expect(last.profile).toEqual({ state: 'Maharashtra', age: 67 })

  // Same tab, another scheme that asks for the state and the age.
  await page.goto('/apply/mmlby')
  await page.getByTestId('consent-accept').click()
  await page.getByRole('button', { name: /Step 4 of 8/ }).click()
  await expect(page.locator('[data-field=state] select')).toHaveValue('Maharashtra')
  await expect(page.locator('[data-field=age] input[type=number]')).toHaveValue('67')
})

test('a suggestion from a scan is used only after the user confirms it', async ({ page }) => {
  await open(page, 'pmkisan')
  await page.getByTestId('consent-accept').click()
  await page.getByRole('button', { name: /Step 3 of 8/ }).click()
  const li = page.locator('li[data-doc-type=aadhaar]').first()
  const key = await li.getAttribute('data-doc')
  await li.locator('[data-action=scan]').click()
  await li.locator(`#apply-${key}-upload`).setInputFiles(`${__dirname}/.generated/aadhaar.jpg`)
  await li.getByRole('button', { name: 'Check document' }).click()
  await expect(li).toHaveAttribute('data-status', 'scanned', { timeout: 180_000 })
  await expect(li).toContainText('Aadhaar Card')
  await expect(li).toContainText(manifest().aadhaar.id!.slice(-4))
  await expect(li).not.toContainText(manifest().aadhaar.id!.slice(0, 8))
  const common = () => page.evaluate(() => JSON.parse(sessionStorage.getItem('suvidha.apply.common') ?? '{"details":{}}').details)
  expect(await common()).toEqual({})

  const name = li.locator('[data-suggestion="detail:full_name"]')
  await expect(name).toContainText('Test User')
  await name.getByRole('button', { name: 'Use this' }).click()
  await li.locator('[data-suggestion="detail:date_of_birth"]').getByRole('button', { name: "Don't use" }).click()
  expect(await common()).toEqual({ full_name: 'Test User' })

  // The wrong document in the same slot is named, and suggests nothing.
  await li.getByRole('button', { name: 'Try another photo' }).click()
  await li.locator(`#apply-${key}-upload`).setInputFiles(`${__dirname}/.generated/pan_card.jpg`)
  await li.getByRole('button', { name: 'Check document' }).click()
  await expect(li).toHaveAttribute('data-status', 'scanned', { timeout: 180_000 })
  await expect(li).toContainText('This looks like: PAN Card. Expected: Aadhaar Card.')
  await expect(li.locator('[data-suggestion]')).toHaveCount(0)

  await page.getByRole('button', { name: /Step 7 of 8/ }).click()
  await expect(page.locator('[data-row=full_name] [data-value]')).toHaveText('Test User')
  await expect(page.locator('[data-row=date_of_birth] [data-value]')).toHaveText('Write this by hand')
})

test('texts in another language: one request with the language only, cached, and never a raw key', async ({ page }) => {
  const rec = record(page)
  await open(page, 'pmkisan', 'hi-IN')
  await expect.poll(() => rec.requests.filter((r) => r.url.endsWith('/ui-strings')).length).toBe(1)
  expect(JSON.parse(rec.requests.find((r) => r.url.endsWith('/ui-strings'))!.body)).toEqual({ language: 'hi' })
  await expect.poll(() => page.evaluate(() => Object.keys(localStorage).filter((k) => k.startsWith('suvidha.apply.ui.hi-IN.')).length)).toBe(1)
  await expectNoRawKeys(page)
  await page.reload()
  await expect(page.getByTestId('consent-accept')).toBeVisible()
  await page.waitForLoadState('networkidle')
  expect(rec.requests.filter((r) => r.url.endsWith('/ui-strings')).length, 'the second visit uses the cache').toBe(1)
  await expectNoRawKeys(page)
})

test('the preparation pages send no referrer and load no analytics', async ({ page }) => {
  const rec = record(page)
  const res = await open(page, 'pmkisan')
  expect(res!.headers()['referrer-policy']).toBe('no-referrer')
  await expect(page.locator('meta[name=referrer]')).toHaveAttribute('content', 'no-referrer')
  await page.waitForLoadState('networkidle')
  expect(rec.requests.filter((r) => r.url.includes('_vercel'))).toEqual([])

  const home = await page.goto('/')
  expect(home!.headers()['referrer-policy']).toBe('strict-origin-when-cross-origin')
})

test('Full mode opens the same flow from the tab', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 })
  await page.addInitScript(() => window.localStorage.setItem('suvidha.language', 'en-IN'))
  await page.goto('/full')
  await page.getByText('Application Prep', { exact: true }).first().click()
  await expect(page.getByText('Search for a scheme and select it first')).toBeVisible()
})
