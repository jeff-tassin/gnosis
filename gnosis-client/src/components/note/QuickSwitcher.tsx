import * as React from 'react'
import { useEffect, useRef, useState } from 'react'
import { CornerDownLeft, Plus } from 'lucide-react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogTitle,
} from '@/components/ui/dialog'
import { useNoteList, useNoteLookup } from '@/hooks/useNotes'
import { useProjectList } from '@/hooks/useProjects'
import { setUiState, useUiState } from '@/lib/uiState'
import { cn } from '@/lib/utils'
import { rankNotes } from './quickSwitcherMatch'
import { useCreateAndOpenNote, useOpenNote } from './wikilinks'

const MAX_RESULTS = 50

function close() {
  setUiState({ quickSwitcherOpen: false })
}

// The dialog's contents. Mounted only while the dialog is open, so the query
// and selection start fresh each time.
function QuickSwitcherPanel() {
  const { projectId: selectedProjectId } = useUiState()
  const { data: notes } = useNoteList()
  const { data: projects } = useProjectList()
  const findNote = useNoteLookup()
  const openNote = useOpenNote()
  const createAndOpen = useCreateAndOpenNote()

  const [query, setQuery] = useState('')
  const [selectedIndex, setSelectedIndex] = useState(0)
  const [error, setError] = useState<string | null>(null)
  const listRef = useRef<HTMLUListElement>(null)

  const results = rankNotes(notes ?? [], query).slice(0, MAX_RESULTS)
  const projectNames = new Map(
    (projects ?? []).map((project) => [project.id, project.name]),
  )

  // As in Obsidian, a title no note has yet can be created on the spot — in
  // the sidebar's project (or the first one, before that is known).
  const newTitle = query.trim()
  const newProjectId = selectedProjectId ?? projects?.[0]?.id ?? null
  const canCreate =
    newTitle !== '' &&
    !newTitle.startsWith('#') &&
    newProjectId !== null &&
    findNote(newTitle) === undefined

  const rowCount = results.length + (canCreate ? 1 : 0)
  const selected = Math.min(selectedIndex, Math.max(rowCount - 1, 0))

  useEffect(() => {
    listRef.current
      ?.querySelector('[aria-selected="true"]')
      ?.scrollIntoView({ block: 'nearest' })
  }, [selected])

  const activate = async (index: number) => {
    if (index < results.length) {
      close()
      await openNote(results[index].id)
      return
    }
    if (canCreate && newProjectId !== null) {
      try {
        await createAndOpen(newTitle, newProjectId)
        close()
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to create note')
      }
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault()
      if (rowCount > 0) setSelectedIndex((selected + 1) % rowCount)
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      if (rowCount > 0) setSelectedIndex((selected - 1 + rowCount) % rowCount)
    } else if (e.key === 'Enter') {
      e.preventDefault()
      if (rowCount > 0) void activate(selected)
    }
  }

  return (
    <>
      <input
        value={query}
        onChange={(e) => {
          setQuery(e.target.value)
          setSelectedIndex(0)
          setError(null)
        }}
        onKeyDown={handleKeyDown}
        placeholder="Find or create a note... (#tag to search by tag)"
        aria-label="Find or create a note"
        role="combobox"
        aria-expanded
        aria-controls="quick-switcher-results"
        autoFocus
        className="w-full border-b bg-transparent px-4 py-3 text-base outline-none placeholder:text-muted-foreground"
      />
      <ul
        ref={listRef}
        id="quick-switcher-results"
        role="listbox"
        className="max-h-80 overflow-y-auto p-1"
      >
        {results.map((note, index) => (
          <li
            key={note.id}
            role="option"
            aria-selected={index === selected}
            className={cn(
              'flex cursor-pointer items-baseline gap-3 rounded-md px-3 py-1.5 text-sm',
              index === selected && 'bg-accent text-accent-foreground',
            )}
            onMouseMove={() => setSelectedIndex(index)}
            onClick={() => void activate(index)}
          >
            <span className="min-w-0 flex-1 truncate">{note.title}</span>
            {note.tags.length > 0 && (
              <span className="max-w-40 shrink-0 truncate text-xs text-violet-300">
                {note.tags.map((tag) => `#${tag}`).join(' ')}
              </span>
            )}
            <span className="shrink-0 text-xs text-muted-foreground">
              {projectNames.get(note.project_id)}
            </span>
          </li>
        ))}
        {canCreate && (
          <li
            role="option"
            aria-selected={selected === results.length}
            className={cn(
              'flex cursor-pointer items-center gap-2 rounded-md px-3 py-1.5 text-sm',
              selected === results.length && 'bg-accent text-accent-foreground',
            )}
            onMouseMove={() => setSelectedIndex(results.length)}
            onClick={() => void activate(results.length)}
          >
            <Plus className="size-3.5 shrink-0" />
            <span className="min-w-0 flex-1 truncate">
              Create "{newTitle}"
            </span>
            <span className="shrink-0 text-xs text-muted-foreground">
              {projectNames.get(newProjectId)}
            </span>
          </li>
        )}
        {rowCount === 0 && (
          <li className="px-3 py-1.5 text-sm text-muted-foreground">
            No notes found.
          </li>
        )}
      </ul>
      <div className="flex items-center gap-4 border-t px-4 py-2 text-xs text-muted-foreground">
        {error ? (
          <span className="text-destructive-foreground">{error}</span>
        ) : (
          <>
            <span>↑↓ to navigate</span>
            <span className="flex items-center gap-1">
              <CornerDownLeft className="size-3" /> to open
            </span>
            <span>esc to dismiss</span>
          </>
        )}
      </div>
    </>
  )
}

// Obsidian-style quick switcher: jump to any note (in any project) by typing
// part of its title. Opened with Ctrl/Cmd+O or the sidebar's search button.
export function QuickSwitcher() {
  const { quickSwitcherOpen } = useUiState()

  return (
    <Dialog
      open={quickSwitcherOpen}
      onOpenChange={(open) => setUiState({ quickSwitcherOpen: open })}
    >
      <DialogContent
        showCloseButton={false}
        className="top-24 translate-y-0 gap-0 overflow-hidden p-0 sm:max-w-xl"
      >
        <DialogTitle className="sr-only">Quick switcher</DialogTitle>
        <DialogDescription className="sr-only">
          Type to find a note by title, or to create a new one.
        </DialogDescription>
        <QuickSwitcherPanel />
      </DialogContent>
    </Dialog>
  )
}
