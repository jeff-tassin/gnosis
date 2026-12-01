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
import { useDeleteNote, type NoteSummaryResponse } from '@/hooks/useNotes'
import * as React from 'react'
import { useState } from 'react'

interface DeleteNoteDialogProps {
  note: NoteSummaryResponse
  // The element that opens the dialog.
  children: React.ReactNode
  // Called after a successful delete (e.g. to navigate away from the note).
  onDeleted?: () => void
}

export function DeleteNoteDialog({
  note,
  children,
  onDeleted,
}: DeleteNoteDialogProps) {
  const [open, setOpen] = useState(false)
  const mutation = useDeleteNote()

  const handleConfirm = () => {
    mutation.mutate(note.id, {
      onSuccess: () => {
        setOpen(false)
        onDeleted?.()
      },
    })
  }

  const handleOpenChange = (newOpen: boolean) => {
    setOpen(newOpen)
    if (!newOpen) mutation.reset()
  }

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogTrigger asChild>{children}</DialogTrigger>
      <DialogContent className="sm:max-w-[425px]">
        <DialogHeader>
          <DialogTitle>Delete Note</DialogTitle>
          <DialogDescription>
            This action cannot be undone. This will permanently delete "
            {note.title}". Links to it from other notes will remain and point
            at a not-yet-created note.
          </DialogDescription>
        </DialogHeader>
        {mutation.isError && (
          <p className="text-sm text-destructive-foreground">
            {mutation.error instanceof Error
              ? mutation.error.message
              : 'Failed to delete note'}
          </p>
        )}
        <DialogFooter>
          <DialogClose asChild>
            <Button variant="outline" type="button">
              Cancel
            </Button>
          </DialogClose>
          <Button
            variant="destructive"
            onClick={handleConfirm}
            disabled={mutation.isPending}
          >
            {mutation.isPending ? 'Deleting...' : 'Delete'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
