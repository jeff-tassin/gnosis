import {
  Outlet,
  createRootRouteWithContext,
  useRouterState,
} from '@tanstack/react-router'

import { AutoLogin } from '@/components/auth/AutoLogin'
import { LoginPage } from '@/components/auth/LoginPage'
import { AppShell } from '@/components/layout/AppShell'
import { useMe } from '@/hooks/useLogin'

import type { QueryClient } from '@tanstack/react-query'

interface MyRouterContext {
  queryClient: QueryClient
}

// Everything in Gnosis is per-user, so the whole app sits behind the login
// page: /me is the source of truth for whether a session exists.
function RootComponent() {
  const { data: me, isLoading } = useMe()
  const pathname = useRouterState({ select: (s) => s.location.pathname })

  // /jeff logs in by itself, so it must render outside the login gate.
  if (pathname === '/jeff') {
    return <AutoLogin />
  }

  // While /me is resolving on first load we don't yet know whether a session
  // cookie is valid, so avoid flashing the login form.
  if (isLoading) {
    return null
  }
  if (!me) {
    return <LoginPage />
  }
  return (
    <AppShell me={me}>
      <Outlet />
    </AppShell>
  )
}

export const Route = createRootRouteWithContext<MyRouterContext>()({
  component: RootComponent,
})
