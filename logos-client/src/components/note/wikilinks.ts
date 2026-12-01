import { useNavigate } from '@tanstack/react-router'
import { useCreateNote, useNoteLookup } from '@/hooks/useNotes'
import { setUiState } from '@/lib/uiState'

// Navigate to a note by id.
export function useOpenNote() {
  const navigate = useNavigate()
  return (noteId: number) =>
    navigate({ to: '/notes/$noteId', params: { noteId: String(noteId) } })
}

// Create a note from just a title and open it in edit mode, ready to write.
// Rejects with the server's message (e.g. a duplicate or invalid title).
export function useCreateAndOpenNote() {
  const createNote = useCreateNote()
  const openNote = useOpenNote()
  return async (title: string, projectId: number) => {
    const created = await createNote.mutateAsync({
      title,
      project_id: projectId,
    })
    setUiState({ mode: 'edit' })
    await openNote(created.id)
  }
}

// Follow a [[wikilink]] by title. A resolved link opens the note; like
// Obsidian, an unresolved link first creates the note — in projectId, the
// project of the note the link was clicked in.
export function useOpenWikiLink(projectId: number) {
  const findNote = useNoteLookup()
  const openNote = useOpenNote()
  const createAndOpen = useCreateAndOpenNote()

  return async (title: string) => {
    const target = findNote(title)
    if (target) {
      await openNote(target.id)
      return
    }
    try {
      await createAndOpen(title, projectId)
    } catch {
      // The title cannot be a note title (e.g. over the length limit): the
      // link simply stays unresolved.
    }
  }
}
