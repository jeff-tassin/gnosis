import { fileURLToPath } from 'node:url'

// How the browser tests reach gnosis-server: the directory its commands run
// in and the environment that points them at the test database.

export const serverDir = fileURLToPath(
  new URL('../../gnosis-server', import.meta.url),
)

// The same variables the server and docker-compose.yml read, so a second
// checkout (a git worktree) can run the suite beside this one.
export const serverPort = process.env.GNOSIS_SERVER_PORT ?? '7078'
const testDbPort = process.env.GNOSIS_TEST_DB_PORT ?? '2347'

export const serverEnv = {
  PYTHONPATH: 'src',
  GNOSIS_SERVER_PORT: serverPort,
  // The test database, never the dev database on 5432.
  GNOSIS_DB_PORT: testDbPort,
}
