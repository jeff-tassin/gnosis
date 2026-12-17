import { defineConfig, devices } from '@playwright/test'

import { serverDir, serverEnv, serverPort } from './e2e/server'

// Browser tests of the built client served by gnosis-server, on a database made
// for this run (../gnosis-server/src/e2e_server.py). Run them with `yarn e2e`,
// which builds the client first.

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
    baseURL: `http://localhost:${serverPort}`,
    trace: 'retain-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
  webServer: {
    command: 'uv run python src/e2e_server.py',
    cwd: serverDir,
    env: serverEnv,
    // 401 without a session, which Playwright counts as "up".
    url: `http://localhost:${serverPort}/api/me`,
    // Never reuse a server that is already on the port: it has another
    // database.
    reuseExistingServer: false,
    // SIGTERM rather than the default SIGKILL, so the server can drop its
    // database.
    gracefulShutdown: { signal: 'SIGTERM', timeout: 10_000 },
    stdout: 'ignore',
    stderr: 'pipe',
  },
})
