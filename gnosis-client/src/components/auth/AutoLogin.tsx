import { useQueryClient } from '@tanstack/react-query'
import { useNavigate } from '@tanstack/react-router'
import { useEffect, useRef } from 'react'

import { useLogin } from '@/hooks/useLogin'

// Dev-only convenience: visiting /jeff logs in as jeff and lands on the home
// page. The credentials are compiled into the bundle, so the feature is
// stripped from production builds (import.meta.env.DEV is false there).
export const AUTO_LOGIN_ENABLED = import.meta.env.DEV

const AUTO_LOGIN_CREDENTIALS = { username: 'jeff', password: 'pass' }

export function AutoLogin() {
  const mutation = useLogin()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  // StrictMode runs effects twice in dev; log in only once.
  const started = useRef(false)

  useEffect(() => {
    if (started.current) {
      return
    }
    started.current = true
    if (!AUTO_LOGIN_ENABLED) {
      void navigate({ to: '/', replace: true })
      return
    }
    mutation.mutate(AUTO_LOGIN_CREDENTIALS, {
      onSuccess: () => {
        // A different user may have been logged in; refetch everything so
        // none of their data lingers in the cache.
        void queryClient.invalidateQueries()
        void navigate({ to: '/', replace: true })
      },
    })
  }, [mutation, navigate, queryClient])

  return (
    <div className="flex h-full items-center justify-center p-4 text-sm text-muted-foreground">
      {mutation.isError
        ? `Auto login failed: ${mutation.error instanceof Error ? mutation.error.message : 'unknown error'}`
        : 'Logging in...'}
    </div>
  )
}
