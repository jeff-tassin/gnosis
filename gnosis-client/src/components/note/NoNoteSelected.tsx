import { Button } from '@/components/ui/button'
import { setUiState } from '@/lib/uiState'
import { CreateNoteDialog } from './CreateNoteDialog'

// The viewer area when no note is open.
export function NoNoteSelected() {
  return (
    <div className="flex h-full flex-col items-center justify-center gap-4 p-8 text-center">
      <img src="/static/favicon.svg" alt="" className="size-16" />
      <p className="text-lg text-muted-foreground">No note is open</p>
      <div className="flex gap-2">
        <CreateNoteDialog>
          <Button>New note</Button>
        </CreateNoteDialog>
        <Button
          variant="outline"
          onClick={() => setUiState({ quickSwitcherOpen: true })}
        >
          Go to note
        </Button>
      </div>
    </div>
  )
}
