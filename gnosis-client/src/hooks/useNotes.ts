import { useCallback, useMemo } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { QueryClient } from '@tanstack/react-query'
import { ApiError, apiFetch } from '@/lib/api'
import { createNoteSaveQueue } from '@/lib/noteSaveQueue'

// Mirrors NoteSummaryResponse in ../gnosis-server/src/routes/api_schemas.py:
// a note without its text. tags have no leading '#'.
export interface NoteSummaryResponse {
  id: number
  title: string
  project_id: number
  tags: string[]
  last_viewed_at: string | null
  created_at: string
  updated_at: string | null
}

// Mirrors NoteResponse: the summary plus the markdown text and the save
// version, which changes on every save and is sent back with the next one.
export interface NoteResponse extends NoteSummaryResponse {
  note: string
  version: number
}

// Mirrors NoteCreate (note optional so a wikilink can create a note from
// just its title)
export interface NoteCreateInput {
  title: string
  note?: string
  project_id: number
}

// Mirrors NoteUpdate. version is the NoteResponse.version the save is based
// on; the server rejects a save based on any other version than the current.
export interface NoteUpdateInput {
  title: string
  note: string
  project_id: number
  version: number
}

// Mirrors STALE_VERSION_DETAIL in ../gnosis-server/src/routes/notes.py: the
// detail of the 409 for a save based on an old version. The duplicate-title
// 409 has a different text.
const STALE_VERSION_DETAIL = 'The note has changed since this version was loaded'

// True when a save was rejected because the note has been saved elsewhere
// (another tab or device, or the server itself) since its version was loaded.
export function isSaveConflict(error: unknown): boolean {
  return (
    error instanceof ApiError &&
    error.status === 409 &&
    error.message === STALE_VERSION_DETAIL
  )
}

export const noteKeys = {
  list: ['notes', 'list'] as const,
  detail: (noteId: number) => ['notes', 'detail', noteId] as const,
}

// The note endpoints are scoped to the authenticated user via the session
// cookie, so the list is "every note of the current user", across projects.
function fetchNoteList(): Promise<NoteSummaryResponse[]> {
  return apiFetch('/notes', { fallback: 'Failed to fetch notes' })
}

function fetchNote(noteId: number): Promise<NoteResponse> {
  return apiFetch(`/notes/${noteId}`, { fallback: 'Failed to fetch note' })
}

function createNote(data: NoteCreateInput): Promise<NoteResponse> {
  return apiFetch('/notes', {
    method: 'POST',
    body: data,
    fallback: 'Failed to create note',
  })
}

function updateNote(
  noteId: number,
  data: NoteUpdateInput,
): Promise<NoteResponse> {
  return apiFetch(`/notes/${noteId}`, {
    method: 'PUT',
    body: data,
    fallback: 'Failed to save note',
  })
}

// One note's saves go out one at a time (see lib/noteSaveQueue.ts).
const queueNoteSave = createNoteSaveQueue(updateNote)

function deleteNote(noteId: number): Promise<void> {
  return apiFetch(`/notes/${noteId}`, {
    method: 'DELETE',
    fallback: 'Failed to delete note',
  })
}

function recordNoteView(noteId: number): Promise<void> {
  return apiFetch(`/notes/${noteId}/views`, {
    method: 'POST',
    fallback: 'Failed to record note view',
  })
}

// One list of summaries feeds the sidebar, the quick switcher, and wikilink
// resolution; filtering and sorting happen client-side (see components/note/noteFilters.ts).
export function useNoteList() {
  return useQuery({
    queryKey: noteKeys.list,
    queryFn: fetchNoteList,
  })
}

export function useNote(noteId: number) {
  return useQuery({
    queryKey: noteKeys.detail(noteId),
    queryFn: () => fetchNote(noteId),
  })
}

// Loads the note as the server has it now, bypassing and refreshing the
// cache. Used to resolve a save conflict.
export function fetchLatestNote(
  queryClient: QueryClient,
  noteId: number,
): Promise<NoteResponse> {
  return queryClient.fetchQuery({
    queryKey: noteKeys.detail(noteId),
    queryFn: () => fetchNote(noteId),
    staleTime: 0,
  })
}

// Case-insensitive title → note lookup over the cached list, for resolving
// [[wikilinks]]. Returns undefined for a title no note has (yet).
export function useNoteLookup() {
  const { data: notes } = useNoteList()
  const byTitle = useMemo(
    () => new Map((notes ?? []).map((note) => [note.title.toLowerCase(), note])),
    [notes],
  )
  return useCallback(
    (title: string) => byTitle.get(title.trim().toLowerCase()),
    [byTitle],
  )
}

// A note change can alter the list (title, tags, project), the tag counts,
// and the projects' note counts.
function invalidateNoteCaches(queryClient: QueryClient) {
  queryClient.invalidateQueries({ queryKey: noteKeys.list })
  queryClient.invalidateQueries({ queryKey: ['tags'] })
  queryClient.invalidateQueries({ queryKey: ['projects'] })
}

export function useCreateNote() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: NoteCreateInput) => createNote(data),
    onSuccess: (note) => {
      queryClient.setQueryData(noteKeys.detail(note.id), note)
      invalidateNoteCaches(queryClient)
    },
  })
}

export function useUpdateNote() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ noteId, data }: { noteId: number; data: NoteUpdateInput }) =>
      queueNoteSave(noteId, data),
    // Defined here rather than per mutate() call so it still runs for a save
    // flushed while the note view unmounts.
    onSuccess: (note) => {
      queryClient.setQueryData(noteKeys.detail(note.id), note)
      invalidateNoteCaches(queryClient)
    },
  })
}

export function useDeleteNote() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (noteId: number) => deleteNote(noteId),
    onSuccess: (_data, noteId) => {
      queryClient.removeQueries({ queryKey: noteKeys.detail(noteId) })
      invalidateNoteCaches(queryClient)
    },
  })
}

// Tells the server the note was opened; only the list's last_viewed_at
// (the "recently viewed" ordering) changes.
export function useRecordNoteView() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (noteId: number) => recordNoteView(noteId),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: noteKeys.list }),
  })
}
