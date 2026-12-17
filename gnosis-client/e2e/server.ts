import { once } from 'node:events'
import { createServer, type AddressInfo } from 'node:net'
import { fileURLToPath } from 'node:url'

// How the browser tests reach gnosis-server: the directory its commands run
// in and the environment they need. They choose the test database themselves
// (gnosis-server/src/db/testing.py).

export const serverDir = fileURLToPath(
  new URL('../../gnosis-server', import.meta.url),
)

// Any free port, so the tests can run while the app is running. It is chosen
// once, in Playwright's main process. Its workers load this file too, and inherit
// the port through the environment.
process.env.GNOSIS_E2E_RUN_PORT ??= String(await freePort())
export const serverPort = Number(process.env.GNOSIS_E2E_RUN_PORT)

export const serverEnv = {
  PYTHONPATH: 'src',
  GNOSIS_SERVER_PORT: String(serverPort),
}

async function freePort(): Promise<number> {
  const server = createServer().listen(0, '0.0.0.0')
  await once(server, 'listening')
  const { port } = server.address() as AddressInfo
  server.close()
  await once(server, 'close')
  return port
}
