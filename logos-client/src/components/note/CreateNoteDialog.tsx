import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { ProjectSelect } from '@/components/project/ProjectSelect'
import { useProjectList } from '@/hooks/useProjects'
import { useUiState } from '@/lib/uiState'
import * as React from 'react'
import { useState } from 'react'
import { useCreateAndOpenNote } from './wikilinks'

interface CreateNoteDialogProps {
  // The element that opens the dialog.
  children: React.ReactNode
}

// Asks for the new note's title and project, then opens the note in edit
// mode. The project defaults to the one selected in the sidebar.
export function CreateNoteDialog({ children }: CreateNoteDialogProps) {
  const { projectId: selectedProjectId } = useUiState()
  const { data: projects } = useProjectList()
  const createAndOpen = useCreateAndOpenNote()

  const [open, setOpen] = useState(false)
  const [title, setTitle] = useState('')
  const [chosenProjectId, setChosenProjectId] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)

  const projectId =
    chosenProjectId ?? selectedProjectId ?? projects?.[0]?.id ?? null

  const handleOpenChange = (newOpen: boolean) => {
    setOpen(newOpen)
    if (!newOpen) {
      setTitle('')
      setChosenProjectId(null)
      setError(null)
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!title.trim()) {
      setError('Enter a title for the note.')
      return
    }
    if (projectId === null) {
      setError('Choose a project for the note.')
      return
    }
    setError(null)
    setPending(true)
    try {
      await createAndOpen(title.trim(), projectId)
      handleOpenChange(false)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create note')
    } finally {
      setPending(false)
    }
  }

  const noProjects = projects !== undefined && projects.length === 0

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogTrigger asChild>{children}</DialogTrigger>
      <DialogContent className="sm:max-w-[480px]">
        <form onSubmit={handleSubmit}>
          <DialogHeader>
            <DialogTitle>New Note</DialogTitle>
            <DialogDescription>
              {noProjects
                ? 'Create a project first — every note belongs to one.'
                : 'Titles are unique: other notes link to this one by its title.'}
            </DialogDescription>
          </DialogHeader>
          <div className="grid gap-4 py-4">
            <div className="grid gap-2">
              <Label htmlFor="new-note-title">Title</Label>
              <Input
                id="new-note-title"
                maxLength={256}
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                disabled={pending || noProjects}
                autoFocus
              />
            </div>
            <div className="grid gap-2">
              <Label>Project</Label>
              <ProjectSelect
                value={projectId}
                onChange={setChosenProjectId}
                className="w-full"
              />
            </div>
            {error && (
              <p className="text-sm text-destructive-foreground">{error}</p>
            )}
          </div>
          <DialogFooter>
            <DialogClose asChild>
              <Button variant="outline" type="button">
                Cancel
              </Button>
            </DialogClose>
            <Button type="submit" disabled={pending || noProjects}>
              {pending ? 'Creating...' : 'Create'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
