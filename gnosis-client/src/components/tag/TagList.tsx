import { useState } from 'react'
import { filterTags } from '@/components/note/noteFilters'
import { Input } from '@/components/ui/input'
import { useTagList } from '@/hooks/useTags'
import { setUiState, useUiState } from '@/lib/uiState'
import { cn } from '@/lib/utils'

// Sidebar "Tags" tab: a searchable list of the tags used in the selected
// project. Picking a tag switches to the note list filtered by it.
export function TagList() {
  const { projectId, tag: activeTag } = useUiState()
  const { data: tags, isLoading, error } = useTagList(projectId)
  const [query, setQuery] = useState('')

  const visible = filterTags(tags ?? [], query)

  return (
    <>
      <div className="p-3">
        <Input
          type="search"
          placeholder="Search tags"
          aria-label="Search tags"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          className="h-8"
        />
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto px-2 pb-2">
        {isLoading && (
          <p className="px-2 text-sm text-muted-foreground">Loading...</p>
        )}
        {error && (
          <p className="px-2 text-sm text-destructive-foreground">
            {error.message}
          </p>
        )}
        {tags && visible.length === 0 && (
          <p className="px-2 text-sm text-muted-foreground">
            {tags.length === 0
              ? 'No tags yet. Add one by typing #tag in a note.'
              : 'No matching tags.'}
          </p>
        )}
        <ul>
          {visible.map((tag) => (
            <li key={tag.tag}>
              <button
                type="button"
                className={cn(
                  'flex w-full items-baseline gap-2 rounded-md px-2 py-1 text-left text-sm hover:bg-sidebar-accent',
                  activeTag?.toLowerCase() === tag.tag.toLowerCase() &&
                    'bg-sidebar-accent',
                )}
                onClick={() => setUiState({ tag: tag.tag, sidebarTab: 'notes' })}
              >
                <span className="min-w-0 flex-1 truncate text-violet-300">
                  #{tag.tag}
                </span>
                <span className="shrink-0 text-xs text-muted-foreground">
                  {tag.note_count}
                </span>
              </button>
            </li>
          ))}
        </ul>
      </div>
    </>
  )
}
