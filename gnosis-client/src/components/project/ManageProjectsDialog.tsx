import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import {
  useCreateProject,
  useDeleteProject,
  useProjectList,
  useUpdateProject,
  type ProjectResponse,
} from '@/hooks/useProjects'
import { FolderCog, Plus, Trash2 } from 'lucide-react'
import * as React from 'react'
import { useState } from 'react'

function errorMessage(error: unknown, fallback: string): string {
  return error instanceof Error ? error.message : fallback
}

interface ProjectRowProps {
  project: ProjectResponse
  onError: (message: string | null) => void
}

// One project: its name is edited in place (saved on Enter or blur), and it
// can be deleted once it holds no notes.
function ProjectRow({ project, onError }: ProjectRowProps) {
  const [name, setName] = useState(project.name)
  const update = useUpdateProject()
  const remove = useDeleteProject()

  const commitName = () => {
    const next = name.trim()
    if (!next || next === project.name) {
      setName(project.name)
      return
    }
    update.mutate(
      { projectId: project.id, data: { name: next } },
      {
        onSuccess: (saved) => {
          setName(saved.name)
          onError(null)
        },
        onError: (err) => {
          setName(project.name)
          onError(errorMessage(err, 'Failed to rename project'))
        },
      },
    )
  }

  const hasNotes = project.note_count > 0

  return (
    <li className="flex items-center gap-2">
      <Input
        value={name}
        maxLength={128}
        aria-label={`Name of project ${project.name}`}
        onChange={(e) => setName(e.target.value)}
        onBlur={commitName}
        onKeyDown={(e) => {
          if (e.key === 'Enter') e.currentTarget.blur()
        }}
        disabled={update.isPending}
      />
      <span className="w-16 shrink-0 text-right text-xs text-muted-foreground">
        {project.note_count} {project.note_count === 1 ? 'note' : 'notes'}
      </span>
      <Button
        variant="ghost"
        size="icon-sm"
        className="text-destructive-foreground"
        title={
          hasNotes
            ? 'Move or delete its notes before deleting this project'
            : 'Delete project'
        }
        aria-label={`Delete project ${project.name}`}
        disabled={hasNotes || remove.isPending}
        onClick={() =>
          remove.mutate(project.id, {
            onSuccess: () => onError(null),
            onError: (err) =>
              onError(errorMessage(err, 'Failed to delete project')),
          })
        }
      >
        <Trash2 />
      </Button>
    </li>
  )
}

// Create, rename, and delete projects.
export function ManageProjectsDialog() {
  const { data: projects } = useProjectList()
  const create = useCreateProject()
  const [newName, setNewName] = useState('')
  const [error, setError] = useState<string | null>(null)

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault()
    const name = newName.trim()
    if (!name) return
    create.mutate(
      { name },
      {
        onSuccess: () => {
          setNewName('')
          setError(null)
        },
        onError: (err) => setError(errorMessage(err, 'Failed to create project')),
      },
    )
  }

  return (
    <Dialog
      onOpenChange={(open) => {
        if (!open) {
          setNewName('')
          setError(null)
        }
      }}
    >
      <DialogTrigger asChild>
        <Button
          variant="ghost"
          size="icon-sm"
          title="Manage projects"
          aria-label="Manage projects"
        >
          <FolderCog />
        </Button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-[480px]">
        <DialogHeader>
          <DialogTitle>Projects</DialogTitle>
          <DialogDescription>
            Notes are organized into projects. Rename a project by editing its
            name.
          </DialogDescription>
        </DialogHeader>
        {projects && projects.length > 0 ? (
          <ul className="grid max-h-72 gap-2 overflow-y-auto pr-1">
            {projects.map((project) => (
              <ProjectRow key={project.id} project={project} onError={setError} />
            ))}
          </ul>
        ) : (
          <p className="text-sm text-muted-foreground">No projects yet.</p>
        )}
        <form onSubmit={handleCreate} className="flex items-center gap-2">
          <Input
            placeholder="New project name"
            maxLength={128}
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            disabled={create.isPending}
          />
          <Button type="submit" disabled={create.isPending || !newName.trim()}>
            <Plus />
            Add
          </Button>
        </form>
        {error && <p className="text-sm text-destructive-foreground">{error}</p>}
      </DialogContent>
    </Dialog>
  )
}
