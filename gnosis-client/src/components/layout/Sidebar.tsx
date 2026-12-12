import { NoteList } from '@/components/note/NoteList'
import { TagList } from '@/components/tag/TagList'
import { setUiState, useUiState, type SidebarTab } from '@/lib/uiState'
import { cn } from '@/lib/utils'

const TABS: { id: SidebarTab; label: string }[] = [
  { id: 'notes', label: 'Notes' },
  { id: 'tags', label: 'Tags' },
]

// Left sidebar: the notes of the current project, or the tags used in it.
// The project itself is chosen in the nav bar.
export function Sidebar() {
  const { sidebarTab } = useUiState()

  return (
    <aside className="flex h-full w-72 shrink-0 flex-col border-r bg-sidebar text-sidebar-foreground">
      <div className="flex border-b px-3 pt-1.5" role="tablist">
        {TABS.map((tab) => (
          <button
            key={tab.id}
            type="button"
            role="tab"
            aria-selected={sidebarTab === tab.id}
            className={cn(
              '-mb-px border-b-2 border-transparent px-3 py-1.5 text-sm text-muted-foreground hover:text-foreground',
              sidebarTab === tab.id && 'border-green-400 text-foreground',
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
    </aside>
  )
}
