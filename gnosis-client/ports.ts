import { existsSync, readFileSync, statSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

// The ports this checkout uses. A git worktree reserves a port slot, and
// scripts/wt writes the slot's ports to gnosis-server/.env (where Docker
// Compose reads it too). The server's side is gnosis-server/src/ports.py.

const thisCheckout = fileURLToPath(new URL('..', import.meta.url))

// The environment variable, else the worktree's slot, else the default. The
// default belongs to the main checkout, so a worktree without a slot is refused.
export function getPort(
  variable: string,
  fallback: number,
  checkout = thisCheckout,
): number {
  const value = process.env[variable] || slotPort(variable, checkout)
  if (value) return Number(value)
  // In a worktree .git is a file that points to the main checkout's .git.
  if (statSync(join(checkout, '.git'), { throwIfNoEntry: false })?.isFile()) {
    throw new Error(
      "This git worktree has no port slot, so it would use the main checkout's" +
        ' ports. Run `scripts/wt init` in it to reserve one.',
    )
  }
  return fallback
}

function slotPort(variable: string, checkout: string): string | undefined {
  const file = join(checkout, 'gnosis-server', '.env')
  if (!existsSync(file)) return undefined
  const line = readFileSync(file, 'utf8')
    .split('\n')
    .find((line) => line.startsWith(`${variable}=`))
  return line?.slice(variable.length + 1).trim()
}
