import { defineConfig, devices } from '@playwright/test'

// Runs against the production build (npm run build) on port 3200; the API is mocked in the specs.
export default defineConfig({
  testDir: './e2e',
  timeout: 60_000,
  expect: { timeout: 15_000 },
  reporter: 'list',
  use: { baseURL: process.env.E2E_BASE_URL ?? 'http://localhost:3200', ...devices['Pixel 7'], locale: 'en-IN' },
  projects: [{ name: 'phone', use: { browserName: 'chromium' } }],
  // E2E_BASE_URL=http://localhost:3000 runs against a server that is already up (the backend's CORS allows port 3000 only)
  webServer: process.env.E2E_BASE_URL ? undefined : { command: 'npx next start -p 3200', url: 'http://localhost:3200/simple', reuseExistingServer: false, timeout: 60_000 },
})
