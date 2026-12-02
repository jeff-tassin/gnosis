import { Link } from '@tanstack/react-router'
import { X } from 'lucide-react'
import { useNoteList } from '@/hooks/useNotes'
import { setUiState, useUiState, type NoteSort } from '@/lib/uiState'
import { cn } from '@/lib/utils'
import { filterNotes, sortNotes } from './noteFilters'

const SORTS: { id: NoteSort; label: string; title: string }[] = [
  { id: 'title', label: 'A–Z', title: 'Alphabetical order' },
  { id: 'viewed', label: 'Recent', title: 'Most recently viewed first' },
]

// Sidebar "Notes" tab: the notes of the selected project (optionally narrowed
// to one tag), alphabetical or most recently viewed first.
export function NoteList() {
  const { projectId, sort, tag } = useUiState()
  const { data: notes, isLoading, error } = useNoteList()

  const visible = sortNotes(filterNotes(notes ?? [], { projectId, tag }), sort)

  return (
    <>
      <div className="flex items-center gap-2 px-3 py-2">
        <div
          className="flex rounded-md bg-sidebar-accent/60 p-0.5"
          role="group"
          aria-label="Sort notes"
        >
          {SORTS.map((option) => (
            <button
              key={option.id}
              type="button"
              title={option.title}
              aria-pressed={sort === option.id}
              className={cn(
                'rounded px-2 py-0.5 text-xs text-muted-foreground hover:text-foreground',
                sort === option.id && 'bg-background text-foreground shadow-xs',
              )}
              onClick={() => setUiState({ sort: option.id })}
            >
              {option.label}
            </button>
          ))}
        </div>
        <span className="ml-auto text-xs text-muted-foreground">
          {visible.length} {visible.length === 1 ? 'note' : 'notes'}
        </span>
      </div>

      {tag !== null && (
        <div className="px-3 pb-2">
          <button
            type="button"
            title="Clear tag filter"
            className="inline-flex max-w-full items-center gap-1 rounded-full bg-violet-500/20 px-2 py-0.5 text-xs text-violet-200 hover:bg-violet-500/30"
            onClick={() => setUiState({ tag: null })}
          >
            <span className="truncate">#{tag}</span>
            <X className="size-3 shrink-0" />
          </button>
        </div>
      )}

      <nav
        className="min-h-0 flex-1 overflow-y-auto px-2 pb-2"
        aria-label="Notes"
      >
        {isLoading && (
          <p className="px-2 text-sm text-muted-foreground">Loading...</p>
        )}
        {error && (
          <p className="px-2 text-sm text-destructive-foreground">
            {error.message}
          </p>
        )}
        {notes && visible.length === 0 && (
          <p className="px-2 text-sm text-muted-foreground">
            {tag !== null ? 'No notes with this tag.' : 'No notes yet.'}
          </p>
        )}
        <ul>
          {visible.map((note) => (
            <li key={note.id}>
              <Link
                to="/notes/$noteId"
                params={{ noteId: String(note.id) }}
                className="block truncate rounded-md px-2 py-1 text-sm text-sidebar-foreground/80 hover:bg-sidebar-accent hover:text-sidebar-foreground"
                activeProps={{
                  className: 'bg-sidebar-accent text-sidebar-foreground',
                }}
              >
                {note.title}
              </Link>
            </li>
          ))}
        </ul>
      </nav>
    </>
  )
}
