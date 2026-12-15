import { randomBytes } from 'node:crypto'
import { fileURLToPath } from 'node:url'

import { getPort } from '../ports'

// How the browser tests reach gnosis-server: the directory its commands run
// in and the environment that points them at the test database.

export const serverDir = fileURLToPath(
  new URL('../../gnosis-server', import.meta.url),
)

// Set when the tests run against an app that is already running.
export const externalBaseUrl = process.env.E2E_BASE_URL

// Not the dev server's port (GNOSIS_SERVER_PORT, 7078), so the tests can run
// while the app is running.
export const serverPort = getPort('GNOSIS_E2E_SERVER_PORT', 7079)
// The same variable docker-compose.yml reads.
const testDbPort = getPort('GNOSIS_TEST_DB_PORT', 2347)

// Every run has its own database, which e2e_server.py creates and drops. The
// name is chosen once, in Playwright's main process; its workers load this file
// too and inherit the name through the environment. The format must match
// gnosis-server/src/db/throwaway_database.py. An app that is already running
// cannot be given a new database, so it uses the container's standing one.
function databaseName(): string {
  if (externalBaseUrl) return 'gnosis'
  process.env.GNOSIS_E2E_RUN_DB ??= `gnosis_test_${Math.floor(Date.now() / 1000)}_${randomBytes(4).toString('hex')}`
  return process.env.GNOSIS_E2E_RUN_DB
}

export const serverEnv = {
  PYTHONPATH: 'src',
  GNOSIS_SERVER_PORT: String(serverPort),
  // The test database, never the dev database on 5432.
  GNOSIS_DB_PORT: String(testDbPort),
  GNOSIS_DB_NAME: databaseName(),
}
