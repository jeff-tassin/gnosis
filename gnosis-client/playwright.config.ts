import { defineConfig, devices } from '@playwright/test'

import { serverDir, serverEnv, serverPort } from './e2e/server'

// Browser tests of the built client served by gnosis-server against the
// throwaway test database (../gnosis-server/docker-compose.yml). Run them with
// `yarn e2e`, which builds the client first.
//
// E2E_BASE_URL points the tests at an app that is already running (a Vite dev
// server, while writing tests). Playwright then starts no server, and the
// server behind that app must itself use the test database, because that is
// where the tests create their users.
const externalBaseUrl = process.env.E2E_BASE_URL

export default defineConfig({
  testDir: './e2e',
  outputDir: './e2e/test-results',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: [
    ['list'],
    ['html', { outputFolder: './e2e/report', open: 'never' }],
  ],
  use: {
    baseURL: externalBaseUrl ?? `http://localhost:${serverPort}`,
    trace: 'retain-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
  webServer: externalBaseUrl
    ? undefined
    : {
        command: 'uv run python src/main.py',
        cwd: serverDir,
        env: serverEnv,
        // 401 without a session, which Playwright counts as "up".
        url: `http://localhost:${serverPort}/api/me`,
        // Never reuse a server that is already on the port: it may be a dev
        // server on the dev database. Playwright fails instead; choose a free
        // port with GNOSIS_SERVER_PORT.
        reuseExistingServer: false,
        stdout: 'ignore',
        stderr: 'pipe',
      },
})
