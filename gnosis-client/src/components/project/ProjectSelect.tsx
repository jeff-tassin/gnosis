import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { useProjectList } from '@/hooks/useProjects'

interface ProjectSelectProps {
  value: number | null
  onChange: (projectId: number) => void
  className?: string
  size?: 'sm' | 'default'
  'aria-label'?: string
}

// Project dropdown, used as the sidebar's current project and as the project
// field of the new-note dialog.
export function ProjectSelect(props: ProjectSelectProps) {
  const { data: projects } = useProjectList()

  return (
    <Select
      value={props.value === null ? '' : String(props.value)}
      onValueChange={(value) => props.onChange(Number(value))}
    >
      <SelectTrigger
        size={props.size}
        className={props.className}
        aria-label={props['aria-label'] ?? 'Project'}
      >
        <SelectValue placeholder="Select a project" />
      </SelectTrigger>
      <SelectContent>
        {(projects ?? []).map((project) => (
          <SelectItem key={project.id} value={String(project.id)}>
            {project.name}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  )
}
