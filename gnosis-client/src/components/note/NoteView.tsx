import { useEffect, useRef, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { useNavigate } from '@tanstack/react-router'
import { BookOpen, Pencil, Trash2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import {
  fetchLatestNote,
  isSaveConflict,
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
// shows it rendered. The title is edited in the header. Text
// changes are saved automatically shortly after typing stops, and when
// leaving the note.
//
// Every save names the note version the draft is based on. When the server
// rejects it because the note was saved elsewhere in the meantime, saving
// stops and a banner offers Keep mine or Reload; saving resumes once the
// user has chosen.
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
  // The note version the draft is based on: the one loaded with it, then the
  // one each save returns. Not note.version, which a background refetch can
  // move ahead of the draft.
  const [baseVersion, setBaseVersion] = useState(note.version)
  // True from a save rejected as based on an old version until the user has
  // chosen Keep mine or Reload. Nothing is saved meanwhile.
  const [conflict, setConflict] = useState(false)
  const [resolving, setResolving] = useState(false)
  // The text of the last failed autosave: it is not retried until edited.
  const [failedText, setFailedText] = useState<string | null>(null)
  const [title, setTitle] = useState(note.title)
  const [error, setError] = useState<string | null>(null)

  const save = (changes: Partial<NoteUpdateInput> = {}) => {
    const data: NoteUpdateInput = {
      title: note.title,
      note: draft,
      project_id: note.project_id,
      version: baseVersion,
      ...changes,
    }
    const textOnly = Object.keys(changes).length === 0
    update.mutate(
      { noteId: note.id, data },
      {
        onSuccess: (saved) => {
          setSavedText(saved.note)
          setBaseVersion(saved.version)
          setTitle(saved.title)
          setFailedText(null)
          setError(null)
        },
        onError: (err) => {
          if (isSaveConflict(err)) {
            setConflict(true)
            setError(null)
            // A rename caught by the conflict is dropped; the banner's
            // choices are about the text.
            if (!textOnly) setTitle(note.title)
            return
          }
          setError(err instanceof Error ? err.message : 'Failed to save note')
          if (textOnly) {
            setFailedText(data.note)
          } else {
            // A rejected rename: put the header back. The text (sent
            // along with it) is still unsaved and autosaves on its own.
            setTitle(note.title)
          }
        },
      },
    )
  }

  // Autosave: once typing pauses, save the text — unless a save is already
  // in flight (this effect re-runs when it settles), this exact text was
  // just rejected, or a save conflict is waiting for the user's choice.
  const isSaving = update.isPending
  useEffect(() => {
    if (draft === savedText || draft === failedText || isSaving || conflict) {
      return
    }
    const timer = setTimeout(save, AUTOSAVE_DELAY_MS)
    return () => clearTimeout(timer)
    // save is recreated every render; the values it reads are listed here.
  }, [
    draft,
    savedText,
    failedText,
    isSaving,
    conflict,
    baseVersion,
    note.title,
    note.project_id,
  ])

  // Leaving the note with unsaved edits (opening another note, logging out
  // of view): save them now. The cache is updated first so that coming
  // straight back shows the edits rather than the stale server copy.
  // During a save conflict nothing is sent: the server would reject it.
  const latest = useRef({ draft, savedText, baseVersion, conflict, note })
  useEffect(() => {
    latest.current = { draft, savedText, baseVersion, conflict, note }
  })
  const { mutate: flushSave } = update
  useEffect(
    () => () => {
      const { draft, savedText, baseVersion, conflict, note } = latest.current
      if (draft === savedText || conflict) return
      queryClient.setQueryData<NoteResponse>(noteKeys.detail(note.id), (cached) =>
        cached ? { ...cached, note: draft } : cached,
      )
      flushSave({
        noteId: note.id,
        data: {
          title: note.title,
          note: draft,
          project_id: note.project_id,
          version: baseVersion,
        },
      })
    },
    [queryClient, flushSave],
  )

  // Opening a note counts as viewing it ("recently viewed" order).
  useEffect(() => {
    recordView(note.id)
  }, [recordView, note.id])

  // The sidebar shows the open note's project: opening a note (from a link
  // or the quick switcher) switches it there, so the note is always in the
  // list. Runs when the note (or its project) changes, not when the
  // sidebar's project does.
  useEffect(() => {
    if (selectedProjectId !== note.project_id) {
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

  // Both ways out of a save conflict start from the note as the server has
  // it now.
  const resolveConflict = async (choice: 'mine' | 'reload') => {
    setResolving(true)
    try {
      const current = await fetchLatestNote(queryClient, note.id)
      if (choice === 'mine') {
        // The browser's text replaces the server's. The title and project
        // stay as the server has them.
        const saved = await update.mutateAsync({
          noteId: note.id,
          data: {
            title: current.title,
            note: draft,
            project_id: current.project_id,
            version: current.version,
          },
        })
        setSavedText(saved.note)
        setBaseVersion(saved.version)
        setTitle(saved.title)
      } else {
        // The unsaved edits are dropped in favour of the server's note.
        setDraft(current.note)
        setSavedText(current.note)
        setBaseVersion(current.version)
        setTitle(current.title)
      }
      setFailedText(null)
      setError(null)
      setConflict(false)
    } catch (err) {
      // Saved elsewhere again between the load and the save: the banner
      // stays and the user chooses again. Anything else is reported.
      if (!isSaveConflict(err)) {
        setError(err instanceof Error ? err.message : 'Failed to load note')
      }
    } finally {
      setResolving(false)
    }
  }

  const status = isSaving
    ? 'Saving...'
    : error
      ? error
      : conflict
        ? 'Saving paused'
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
          disabled={conflict}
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

      {conflict && (
        <div
          role="alert"
          className="flex flex-wrap items-center gap-x-4 gap-y-2 border-b bg-muted px-6 py-3 text-sm"
        >
          <p className="min-w-60 flex-1">
            <span className="font-medium">
              This note was changed somewhere else.
            </span>{' '}
            Your edits are not being saved. Keep mine replaces the saved note
            with the text shown here; Reload discards your unsaved edits and
            loads the saved note.
          </p>
          <div className="flex gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={resolving}
              onClick={() => resolveConflict('mine')}
            >
              Keep mine
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={resolving}
              onClick={() => resolveConflict('reload')}
            >
              Reload
            </Button>
          </div>
        </div>
      )}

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
