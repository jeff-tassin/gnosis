import { execFile } from 'node:child_process'
import { randomUUID } from 'node:crypto'
import { promisify } from 'node:util'

import { test as base, expect, type Page } from '@playwright/test'

import { serverDir, serverEnv } from './server'

const run = promisify(execFile)

export interface TestUser {
  username: string
  password: string
}

// There is no sign-up page, so users are made by a server script
// (../gnosis-server/src/e2e_user.py) that writes to the test database.
async function e2eUser(...args: string[]): Promise<void> {
  await run('uv', ['run', 'python', 'src/e2e_user.py', ...args], {
    cwd: serverDir,
    env: { ...process.env, ...serverEnv },
  })
}

interface Fixtures {
  // A fresh user with the starter project "Personal" and no notes. Removed,
  // with everything they own, when the test ends.
  user: TestUser
  // A page already logged in as `user`, showing the app shell.
  loggedInPage: Page
}

export const test = base.extend<Fixtures>({
  user: async ({}, use) => {
    const user = {
      username: `e2e-${randomUUID().slice(0, 8)}`,
      password: randomUUID(),
    }
    await e2eUser('create', user.username, user.password)
    await use(user)
    await e2eUser('delete', user.username)
  },

  loggedInPage: async ({ page, user }, use) => {
    // Through the API, not the login form: the page shares its cookies with
    // page.request, and only the login tests need to exercise the form.
    const response = await page.request.post('/api/login', { data: user })
    expect(response.ok()).toBe(true)
    await page.goto('/')
    await expect(page.getByRole('navigation', { name: 'Main' })).toBeVisible()
    await use(page)
  },
})

export { expect }
