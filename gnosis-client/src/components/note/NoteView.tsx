import { useEffect, useRef, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { useNavigate } from '@tanstack/react-router'
import { BookOpen, Pencil, Trash2 } from 'lucide-react'
import { ProjectSelect } from '@/components/project/ProjectSelect'
import { Button } from '@/components/ui/button'
import {
  noteKeys,
  useRecordNoteView,
  useUpdateNote,
  type NoteResponse,
  type NoteUpdateInput,
} from '@/hooks/useNotes'
import { setUiState, useUiState, type NoteMode } from '@/lib/uiState'
import { cn } from '@/lib/utils'
import { DeleteNoteDialog } from './DeleteNoteDialog'
import { NoteEditor } from './NoteEditor'
import { NoteMarkdown } from './NoteMarkdown'

// How long typing must pause before the text is saved.
const AUTOSAVE_DELAY_MS = 800

const MODES: { id: NoteMode; label: string; icon: typeof Pencil }[] = [
  { id: 'edit', label: 'Edit', icon: Pencil },
  { id: 'live', label: 'Live', icon: BookOpen },
]

const MODE_SHORTCUT = /Mac|iPhone|iPad/.test(navigator.platform)
  ? '⌘E'
  : 'Ctrl+E'

interface NoteViewProps {
  note: NoteResponse
}

// The note viewer. Edit mode shows the markdown text in an editor; live mode
// shows it rendered. The title and project are edited in the header. Text
// changes are saved automatically shortly after typing stops, and when
// leaving the note.
export function NoteView({ note }: NoteViewProps) {
  const { mode, projectId: selectedProjectId } = useUiState()
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const update = useUpdateNote()
  const { mutate: recordView } = useRecordNoteView()

  // draft is what the editor shows; savedText is the last text the server
  // confirmed. They differ while there are unsaved edits.
  const [draft, setDraft] = useState(note.note)
  const [savedText, setSavedText] = useState(note.note)
  // The text of the last failed autosave: it is not retried until edited.
  const [failedText, setFailedText] = useState<string | null>(null)
  const [title, setTitle] = useState(note.title)
  const [error, setError] = useState<string | null>(null)

  const save = (changes: Partial<NoteUpdateInput> = {}) => {
    const data: NoteUpdateInput = {
      title: note.title,
      note: draft,
      project_id: note.project_id,
      ...changes,
    }
    const textOnly = Object.keys(changes).length === 0
    update.mutate(
      { noteId: note.id, data },
      {
        onSuccess: (saved) => {
          setSavedText(saved.note)
          setTitle(saved.title)
          setFailedText(null)
          setError(null)
        },
        onError: (err) => {
          setError(err instanceof Error ? err.message : 'Failed to save note')
          if (textOnly) {
            setFailedText(data.note)
          } else {
            // A rejected rename or move: put the header back. The text (sent
            // along with it) is still unsaved and autosaves on its own.
            setTitle(note.title)
          }
        },
      },
    )
  }

  // Autosave: once typing pauses, save the text — unless a save is already
  // in flight (this effect re-runs when it settles) or this exact text was
  // just rejected.
  const isSaving = update.isPending
  useEffect(() => {
    if (draft === savedText || draft === failedText || isSaving) return
    const timer = setTimeout(save, AUTOSAVE_DELAY_MS)
    return () => clearTimeout(timer)
    // save is recreated every render; the values it reads are listed here.
  }, [draft, savedText, failedText, isSaving, note.title, note.project_id])

  // Leaving the note with unsaved edits (opening another note, logging out
  // of view): save them now. The cache is updated first so that coming
  // straight back shows the edits rather than the stale server copy.
  const latest = useRef({ draft, savedText, note })
  useEffect(() => {
    latest.current = { draft, savedText, note }
  })
  const { mutate: flushSave } = update
  useEffect(
    () => () => {
      const { draft, savedText, note } = latest.current
      if (draft === savedText) return
      queryClient.setQueryData<NoteResponse>(noteKeys.detail(note.id), (cached) =>
        cached ? { ...cached, note: draft } : cached,
      )
      flushSave({
        noteId: note.id,
        data: { title: note.title, note: draft, project_id: note.project_id },
      })
    },
    [queryClient, flushSave],
  )

  // Opening a note counts as viewing it ("recently viewed" order).
  useEffect(() => {
    recordView(note.id)
  }, [recordView, note.id])

  // Following a link or the quick switcher into another project brings the
  // sidebar along, so the open note is always in the list. Runs when the
  // note (or its project) changes, not when the sidebar's project does.
  useEffect(() => {
    if (selectedProjectId !== null && selectedProjectId !== note.project_id) {
      setUiState({ projectId: note.project_id })
    }
  }, [note.id, note.project_id])

  // Ctrl/Cmd+E toggles between edit and live mode, as in Obsidian.
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && !e.altKey && e.key.toLowerCase() === 'e') {
        e.preventDefault()
        setUiState({ mode: mode === 'edit' ? 'live' : 'edit' })
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [mode])

  const commitTitle = () => {
    const next = title.trim()
    if (!next || next === note.title) {
      setTitle(note.title)
      return
    }
    save({ title: next })
  }

  const status = isSaving
    ? 'Saving...'
    : error
      ? error
      : draft !== savedText
        ? 'Unsaved changes'
        : 'Saved'

  return (
    <div className="flex h-full flex-col">
      <header className="flex flex-wrap items-center gap-2 border-b px-6 py-3">
        <input
          value={title}
          maxLength={256}
          aria-label="Note title"
          className="min-w-40 flex-1 truncate bg-transparent text-2xl font-bold outline-none"
          onChange={(e) => {
            setTitle(e.target.value)
            setError(null)
          }}
          onBlur={commitTitle}
          onKeyDown={(e) => {
            if (e.key === 'Enter') e.currentTarget.blur()
            if (e.key === 'Escape') {
              setTitle(note.title)
              e.currentTarget.blur()
            }
          }}
        />
        <span
          role="status"
          className={cn(
            'max-w-64 truncate text-xs text-muted-foreground',
            error && !isSaving && 'text-destructive-foreground',
          )}
          title={status}
        >
          {status}
        </span>
        <ProjectSelect
          size="sm"
          value={note.project_id}
          onChange={(projectId) => {
            if (projectId !== note.project_id) save({ project_id: projectId })
          }}
          aria-label="Note project"
          className="max-w-44"
        />
        <div
          className="flex rounded-md bg-muted p-0.5"
          role="group"
          aria-label={`View mode (${MODE_SHORTCUT} to toggle)`}
        >
          {MODES.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              type="button"
              aria-pressed={mode === id}
              title={`${label} mode (${MODE_SHORTCUT} to toggle)`}
              className={cn(
                'flex items-center gap-1.5 rounded px-2.5 py-1 text-sm text-muted-foreground hover:text-foreground',
                mode === id && 'bg-background text-foreground shadow-xs',
              )}
              onClick={() => setUiState({ mode: id })}
            >
              <Icon className="size-3.5" />
              {label}
            </button>
          ))}
        </div>
        <DeleteNoteDialog note={note} onDeleted={() => navigate({ to: '/' })}>
          <Button
            variant="ghost"
            size="icon-sm"
            className="text-destructive-foreground"
            title="Delete note"
            aria-label="Delete note"
          >
            <Trash2 />
          </Button>
        </DeleteNoteDialog>
      </header>

      {mode === 'edit' ? (
        <NoteEditor value={draft} onChange={setDraft} className="px-6 py-4" />
      ) : (
        <div className="min-h-0 flex-1 overflow-y-auto px-6 py-4">
          {draft.trim() ? (
            <NoteMarkdown
              text={draft}
              projectId={note.project_id}
              className="mx-auto max-w-3xl"
            />
          ) : (
            <p className="text-muted-foreground">
              This note is empty. Switch to edit mode ({MODE_SHORTCUT}) to
              start writing.
            </p>
          )}
        </div>
      )}
    </div>
  )
}
