import * as React from 'react'
import { useEffect } from 'react'
import { QuickSwitcher } from '@/components/note/QuickSwitcher'
import type { MeResponse } from '@/hooks/useLogin'
import { setUiState } from '@/lib/uiState'
import { Sidebar } from './Sidebar'

interface AppShellProps {
  me: MeResponse
  children: React.ReactNode
}

// The logged-in layout: the note sidebar on the left, the note viewer (the
// routed page) to its right, and the quick switcher on Ctrl/Cmd+O.
export function AppShell({ me, children }: AppShellProps) {
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && !e.altKey && e.key.toLowerCase() === 'o') {
        e.preventDefault()
        setUiState({ quickSwitcherOpen: true })
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [])

  return (
    <div className="flex h-full">
      <Sidebar me={me} />
      <main className="h-full min-w-0 flex-1">{children}</main>
      <QuickSwitcher />
    </div>
  )
}
