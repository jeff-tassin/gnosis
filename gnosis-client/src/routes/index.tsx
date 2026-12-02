import { createFileRoute } from '@tanstack/react-router'
import { NoNoteSelected } from '@/components/note/NoNoteSelected'

export const Route = createFileRoute('/')({
  component: NoNoteSelected,
})
