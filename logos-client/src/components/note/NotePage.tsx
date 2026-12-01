import { useNote } from '@/hooks/useNotes'
import { NoteView } from './NoteView'

interface NotePageProps {
  noteId: number
}

// Loads one note for the viewer. NoteView is keyed by the note id so its
// editing state (the unsaved draft) starts fresh for every note.
export function NotePage({ noteId }: NotePageProps) {
  const { data: note, isLoading, error } = useNote(noteId)

  if (isLoading) {
    return <p className="p-8 text-muted-foreground">Loading...</p>
  }
  if (error || !note) {
    return (
      <p className="p-8 text-muted-foreground">
        {error?.message ?? 'Note not found'}
      </p>
    )
  }
  return <NoteView key={note.id} note={note} />
}
