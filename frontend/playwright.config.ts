import { resolve } from 'node:path'
import { defineConfig } from '@playwright/test'

/**
 * End-to-end tests of the application-preparation flow, against the real backend with the LLM off.
 *
 *   npm run e2e
 *
 * Starts both servers unless they are already running: the backend on 8018 (it loads its models
 * first, which takes a few minutes) and a production build of this app on 3018. Uses the Edge that
 * is installed, so no browser is downloaded. E2E_PYTHON overrides the backend's interpreter.
 */
const WEB = 'http://localhost:3018'
const API = 'http://127.0.0.1:8018'
const python = process.env.E2E_PYTHON ?? resolve(__dirname, '../../suvidha-ai/backend/.venv/Scripts/python.exe')

export default defineConfig({
  testDir: './e2e',
  globalSetup: './e2e/global-setup.ts',
  timeout: 8 * 60_000,
  expect: { timeout: 20_000 },
  workers: 1, // the document reader is heavy, and the tests share one backend rate limit
  reporter: [['list']],
  use: {
    baseURL: WEB,
    channel: 'msedge',
    viewport: { width: 390, height: 844 }, // a phone: most citizens use one
    trace: 'retain-on-failure',
  },
  webServer: [
    {
      command: `"${python}" -m uvicorn app.main:app --port 8018`,
      cwd: resolve(__dirname, '../backend'),
      url: `${API}/api/v1/health`,
      env: { LLM_DISABLED: '1', SMART_SEARCH_CACHE: '0', CORS_ORIGINS: WEB },
      timeout: 6 * 60_000,
      reuseExistingServer: true,
    },
    {
      command: 'npm run build && npx next start -p 3018',
      url: `${WEB}/apply/pmkisan`,
      env: { NEXT_PUBLIC_API_URL: `${API}/api/v1` },
      timeout: 10 * 60_000,
      reuseExistingServer: true,
    },
  ],
})
