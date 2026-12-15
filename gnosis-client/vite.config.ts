import { configDefaults, defineConfig } from 'vitest/config'
import type { ServerOptions } from 'vite'
import viteReact from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

import { tanstackRouter } from '@tanstack/router-plugin/vite'
import { fileURLToPath, URL } from 'node:url'

import { getPort } from './ports'

// https://vitejs.dev/config/
export default defineConfig(({ command, mode }) => ({
  plugins: [
    tanstackRouter({
      target: 'react',
      autoCodeSplitting: true,
    }),
    viteReact(),
    tailwindcss(),
  ],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  test: {
    // e2e/ holds the Playwright suite (`yarn e2e`), not Vitest tests.
    exclude: [...configDefaults.exclude, 'e2e/**'],
  },
  server: command === 'serve' && mode !== 'test' ? devServer() : undefined,
}))

// Only `yarn dev` needs ports, so builds and unit tests also run in a worktree
// that has no port slot.
function devServer(): ServerOptions {
  // The server finds its port the same way (gnosis-server/src/main.py).
  const serverUrl = `http://localhost:${getPort('GNOSIS_SERVER_PORT', 7078)}`
  return {
    port: getPort('GNOSIS_CLIENT_PORT', 4003),
    // Fail when the port is taken instead of silently moving to the next one,
    // which would leave two checkouts guessing which app is on which port.
    strictPort: true,
    proxy: {
      // The gnosis-server mounts its API under /api.
      // The proxy strips the /api prefix before forwarding.
      '/api': {
        target: `${serverUrl}/api`,
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
      '/static': {
        target: serverUrl,
        changeOrigin: true,
      },
    },
  }
}
