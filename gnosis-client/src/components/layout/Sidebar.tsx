import { useEffect } from 'react'
import { LogOut, Plus, Search } from 'lucide-react'
import { CreateNoteDialog } from '@/components/note/CreateNoteDialog'
import { NoteList } from '@/components/note/NoteList'
import { ProjectSelect } from '@/components/project/ProjectSelect'
import { ManageProjectsDialog } from '@/components/project/ManageProjectsDialog'
import { TagList } from '@/components/tag/TagList'
import { Button } from '@/components/ui/button'
import { useLogout, type MeResponse } from '@/hooks/useLogin'
import { useProjectList } from '@/hooks/useProjects'
import { setUiState, useUiState, type SidebarTab } from '@/lib/uiState'
import { cn } from '@/lib/utils'

const TABS: { id: SidebarTab; label: string }[] = [
  { id: 'notes', label: 'Notes' },
  { id: 'tags', label: 'Tags' },
]

// Shown next to the quick switcher button.
const SWITCHER_SHORTCUT = /Mac|iPhone|iPad/.test(navigator.platform)
  ? '⌘O'
  : 'Ctrl+O'

interface SidebarProps {
  me: MeResponse
}

// Left sidebar: the current project's picker, then the notes of that project
// (or the tags used in it), with the account at the bottom.
export function Sidebar({ me }: SidebarProps) {
  const { projectId, sidebarTab } = useUiState()
  const { data: projects } = useProjectList()
  const logout = useLogout()

  // The sidebar always shows one project. With none chosen yet, or when the
  // remembered one is gone (deleted, or left over from another account on
  // this browser), fall back to the first project.
  useEffect(() => {
    if (!projects) return
    if (!projects.some((project) => project.id === projectId)) {
      const fallback = projects[0]?.id ?? null
      if (fallback !== projectId) setUiState({ projectId: fallback })
    }
  }, [projectId, projects])

  return (
    <aside className="flex h-full w-72 shrink-0 flex-col border-r bg-sidebar text-sidebar-foreground">
      <div className="flex items-center gap-1 px-3 pt-3">
        <span className="flex flex-1 items-center gap-2 text-lg font-semibold tracking-tight">
          <img src="/static/favicon.svg" alt="" className="size-6" />
          Gnosis
        </span>
        <Button
          variant="ghost"
          size="icon-sm"
          title={`Quick switcher (${SWITCHER_SHORTCUT})`}
          aria-label="Open quick switcher"
          onClick={() => setUiState({ quickSwitcherOpen: true })}
        >
          <Search />
        </Button>
        <CreateNoteDialog>
          <Button
            variant="ghost"
            size="icon-sm"
            title="New note"
            aria-label="New note"
          >
            <Plus />
          </Button>
        </CreateNoteDialog>
      </div>

      <div className="flex items-center gap-1 px-3 py-3">
        <ProjectSelect
          value={projectId}
          onChange={(id) => setUiState({ projectId: id })}
          aria-label="Current project"
          className="min-w-0 flex-1"
        />
        <ManageProjectsDialog />
      </div>

      <div className="flex border-b px-3" role="tablist">
        {TABS.map((tab) => (
          <button
            key={tab.id}
            type="button"
            role="tab"
            aria-selected={sidebarTab === tab.id}
            className={cn(
              '-mb-px border-b-2 border-transparent px-3 py-1.5 text-sm text-muted-foreground hover:text-foreground',
              sidebarTab === tab.id && 'border-violet-400 text-foreground',
            )}
            onClick={() => setUiState({ sidebarTab: tab.id })}
          >
            {tab.label}
          </button>
        ))}
      </div>

      <div className="flex min-h-0 flex-1 flex-col">
        {sidebarTab === 'notes' ? <NoteList /> : <TagList />}
      </div>

      <div className="flex items-center gap-2 border-t px-3 py-2">
        <span className="min-w-0 flex-1 truncate text-sm text-muted-foreground">
          {me.first_name ?? me.username}
        </span>
        <Button
          variant="ghost"
          size="icon-sm"
          title="Log out"
          aria-label="Log out"
          onClick={() => logout.mutate()}
          disabled={logout.isPending}
        >
          <LogOut />
        </Button>
      </div>
    </aside>
  )
}
