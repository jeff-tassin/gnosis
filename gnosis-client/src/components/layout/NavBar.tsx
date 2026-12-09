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
interface NavBarProps {
  me: MeResponse
}

export function NavBar({ me }: NavBarProps) {
  const { projectId } = useUiState()
  useEnsureCurrentProject()

  return (
    <header className="flex h-16 shrink-0 items-center gap-6 border-b bg-background px-6">
      <div className="flex min-w-0 flex-1 items-center">
        <Brand />
      </div>
      <nav aria-label="Main" className="flex items-center gap-7">
        <div className="flex items-center gap-2.5">
          <ProjectSelect
            value={projectId}
            onChange={(id) => setUiState({ projectId: id })}
            aria-label="Current project"
            size="sm"
            className="w-57 rounded-[10px] border-white/15 dark:bg-white/5 dark:hover:bg-white/10"
          />
          <ManageProjectsDialog />
        </div>
        <div className="flex items-center gap-2.5">
          <Button
            size="xs"
            title={`Find a note (${SWITCHER_SHORTCUT})`}
            onClick={() => setUiState({ quickSwitcherOpen: true })}
          >
            <Search />
            Find Note
          </Button>
          <CreateNoteDialog>
            <Button size="xs">
              <Plus />
              New Note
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
          TODO
        </Button>
        <UserMenu me={me} />
      </nav>
    </header>
  )
}

// The bee mark and the wordmark. Deliberately not a link. The PNG is 64px,
// so it stays sharp at 36px on high-density screens.
function Brand() {
  return (
    <span className="flex shrink-0 items-center gap-2.5 text-2xl font-bold tracking-tight text-foreground">
      <img
        src="/static/gnosis_bee_dark_64.png"
        alt=""
        className="size-9"
      />
      <span>
        <span className="text-green-400">G</span>nosis
      </span>
    </span>
  )
}
