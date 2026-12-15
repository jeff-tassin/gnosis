import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { afterEach, beforeEach, expect, test, vi } from 'vitest'

import { getPort } from './ports'

const variable = 'GNOSIS_CLIENT_PORT'
let checkout: string

beforeEach(() => {
  vi.stubEnv(variable, undefined)
  checkout = mkdtempSync(join(tmpdir(), 'gnosis-ports-'))
  mkdirSync(join(checkout, 'gnosis-server'))
})

afterEach(() => {
  vi.unstubAllEnvs()
  rmSync(checkout, { recursive: true })
})

const makeWorktree = () =>
  writeFileSync(join(checkout, '.git'), 'gitdir: /main/.git/worktrees/wt\n')
const reserve = () =>
  writeFileSync(
    join(checkout, 'gnosis-server', '.env'),
    `# Slot 2\n${variable}=4023\n`,
  )

test('the main checkout uses the default', () => {
  mkdirSync(join(checkout, '.git'))
  expect(getPort(variable, 4003, checkout)).toBe(4003)
})

test('a worktree uses its slot', () => {
  makeWorktree()
  reserve()
  expect(getPort(variable, 4003, checkout)).toBe(4023)
})

test('a worktree without a slot is refused', () => {
  makeWorktree()
  expect(() => getPort(variable, 4003, checkout)).toThrow('scripts/wt init')
})

test('an environment variable wins', () => {
  makeWorktree()
  reserve()
  vi.stubEnv(variable, '9000')
  expect(getPort(variable, 4003, checkout)).toBe(9000)
})
