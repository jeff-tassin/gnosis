import { ListChecks, Plus, Search } from 'lucide-react'
import { CreateNoteDialog } from '@/components/note/CreateNoteDialog'
import { ManageProjectsDialog } from '@/components/project/ManageProjectsDialog'
import { ProjectSelect } from '@/components/project/ProjectSelect'
import { Button } from '@/components/ui/button'
import type { MeResponse } from '@/hooks/useLogin'
import { useEnsureCurrentProject } from '@/hooks/useProjects'
import { SWITCHER_SHORTCUT } from '@/lib/shortcuts'
import { setUiState, useUiState } from '@/lib/uiState'
import { UserMenu } from './UserMenu'

// Full-width top bar of the logged-in layout. The brand sits on the left and
// the global controls (project picker, Find Note, New Note, TODO, user menu)
// are grouped on the right, inside the <nav>.
//
// It narrows in steps and every control stays in the bar (D7): below lg the
// labeled buttons show only their icons and the picker shrinks; below md the
// wordmark and the user's name are hidden; below sm the spacing tightens and
// the picker takes whatever width is left.
interface NavBarProps {
  me: MeResponse
}

export function NavBar({ me }: NavBarProps) {
  const { projectId } = useUiState()
  useEnsureCurrentProject()

  return (
    <header className="flex h-16 shrink-0 items-center gap-3 border-b bg-background px-3 sm:gap-6 sm:px-6">
      <Brand />
      <nav
        aria-label="Main"
        className="flex min-w-0 flex-1 items-center justify-end gap-2 sm:gap-4 lg:gap-7"
      >
        <div className="flex min-w-0 flex-1 items-center gap-1 sm:flex-none sm:gap-2.5">
          <ProjectSelect
            value={projectId}
            onChange={(id) => setUiState({ projectId: id })}
            aria-label="Current project"
            size="sm"
            className="w-full min-w-0 rounded-[10px] sm:w-40 lg:w-57 border-white/15 dark:bg-white/5 dark:hover:bg-white/10"
          />
          <ManageProjectsDialog />
        </div>
        <div className="flex items-center gap-1.5 sm:gap-2.5">
          <Button
            size="xs"
            title={`Find a note (${SWITCHER_SHORTCUT})`}
            onClick={() => setUiState({ quickSwitcherOpen: true })}
          >
            <Search />
            <ButtonLabel>Find Note</ButtonLabel>
          </Button>
          <CreateNoteDialog>
            <Button size="xs" title="New note">
              <Plus />
              <ButtonLabel>New Note</ButtonLabel>
            </Button>
          </CreateNoteDialog>
        </div>
        {/* Placeholder until the TODO feature exists (D1). aria-disabled
            rather than disabled keeps the designed look and lets the
            tooltip show. */}
        <Button
          size="xs"
          aria-disabled="true"
          title="TODO list (coming soon)"
          className="cursor-default hover:bg-primary"
        >
          <ListChecks />
          <ButtonLabel>TODO</ButtonLabel>
        </Button>
        <UserMenu me={me} />
      </nav>
    </header>
  )
}

// A nav button's text. Below lg it is hidden visually but still names the
// button for assistive technology, leaving an icon-only button.
function ButtonLabel({ children }: { children: string }) {
  return <span className="sr-only lg:not-sr-only">{children}</span>
}

// The bee mark and the wordmark; the wordmark is hidden below md. Deliberately not a link. The PNG is 64px,
// so it stays sharp at 36px on high-density screens.
function Brand() {
  return (
    <span className="flex shrink-0 items-center gap-2.5 text-2xl font-bold tracking-tight text-foreground">
      <img
        src="/static/gnosis_bee_dark_64.png"
        alt=""
        className="size-9"
      />
      <span className="hidden md:inline">
        <span className="text-green-400">G</span>nosis
      </span>
    </span>
  )
}
