import { configDefaults, defineConfig } from 'vitest/config'
import type { ServerOptions } from 'vite'
import viteReact from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

import { tanstackRouter } from '@tanstack/router-plugin/vite'
import { fileURLToPath, URL } from 'node:url'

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

function devServer(): ServerOptions {
  // The server reads the same variable (gnosis-server/src/main.py).
  const serverUrl = `http://localhost:${process.env.GNOSIS_SERVER_PORT || 7078}`
  return {
    port: Number(process.env.GNOSIS_CLIENT_PORT || 4003),
    // Fail when the port is taken instead of silently moving to the next one,
    // where nobody would look for the app.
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
