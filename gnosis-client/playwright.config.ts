import { defineConfig, devices } from '@playwright/test'

import { externalBaseUrl, serverDir, serverEnv, serverPort } from './e2e/server'

// Browser tests of the built client served by gnosis-server, on a database made
// for this run (../gnosis-server/src/e2e_server.py). Run them with `yarn e2e`,
// which builds the client first.
//
// E2E_BASE_URL points the tests at an app that is already running (a Vite dev
// server, while writing tests). Playwright then starts no server, and the
// server behind that app must itself use the test container's standing `gnosis`
// database, because that is where the tests then create their users.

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
        command: 'uv run python src/e2e_server.py',
        cwd: serverDir,
        env: serverEnv,
        // 401 without a session, which Playwright counts as "up".
        url: `http://localhost:${serverPort}/api/me`,
        // Never reuse a server that is already on the port: it has another
        // database. Playwright fails instead; choose a free port with
        // GNOSIS_E2E_SERVER_PORT.
        reuseExistingServer: false,
        // Long enough to start the test container, and to download its image.
        timeout: 180_000,
        // SIGTERM rather than the default SIGKILL, so the server can drop its
        // database.
        gracefulShutdown: { signal: 'SIGTERM', timeout: 10_000 },
        stdout: 'ignore',
        stderr: 'pipe',
      },
})
