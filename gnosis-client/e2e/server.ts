import { randomBytes } from 'node:crypto'
import { once } from 'node:events'
import { createServer, type AddressInfo } from 'node:net'
import { fileURLToPath } from 'node:url'

// How the browser tests reach gnosis-server: the directory its commands run
// in and the environment that points them at the run's port and database.

export const serverDir = fileURLToPath(
  new URL('../../gnosis-server', import.meta.url),
)

// The port and the database name are chosen once, in Playwright's main process.
// Its workers load this file too, and inherit both through the environment.

// Any free port, so the tests can run while the app or another run is running.
process.env.GNOSIS_E2E_RUN_PORT ??= String(await freePort())
export const serverPort = Number(process.env.GNOSIS_E2E_RUN_PORT)

// Every run has its own database, which e2e_server.py creates and drops. The
// name's format must match gnosis-server/src/db/throwaway_database.py.
process.env.GNOSIS_E2E_RUN_DB ??= `gnosis_test_${Math.floor(Date.now() / 1000)}_${randomBytes(4).toString('hex')}`

export const serverEnv = {
  PYTHONPATH: 'src',
  GNOSIS_SERVER_PORT: String(serverPort),
  GNOSIS_DB_NAME: process.env.GNOSIS_E2E_RUN_DB,
}

async function freePort(): Promise<number> {
  const server = createServer().listen(0, '0.0.0.0')
  await once(server, 'listening')
  const { port } = server.address() as AddressInfo
  server.close()
  await once(server, 'close')
  return port
}
