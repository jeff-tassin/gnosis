import {
  Select,
  SelectContent,
  SelectItem,
  SelectSeparator,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { useProjectList } from '@/hooks/useProjects'

const ALL = 'all'

type ProjectSelectProps = {
  className?: string
  size?: 'sm' | 'default'
  'aria-label'?: string
} & (
  | {
      // With "All projects" as the first choice, reported as null.
      includeAll: true
      value: number | null
      onChange: (projectId: number | null) => void
    }
  | {
      includeAll?: false
      value: number | null
      onChange: (projectId: number) => void
    }
)

// Project dropdown, used as the sidebar's project filter (with an
// "All projects" choice) and as a note's project field (without).
export function ProjectSelect(props: ProjectSelectProps) {
  const { data: projects } = useProjectList()

  const handleChange = (value: string) => {
    if (props.includeAll) {
      props.onChange(value === ALL ? null : Number(value))
    } else {
      props.onChange(Number(value))
    }
  }

  return (
    <Select
      value={props.value === null ? (props.includeAll ? ALL : '') : String(props.value)}
      onValueChange={handleChange}
    >
      <SelectTrigger
        size={props.size}
        className={props.className}
        aria-label={props['aria-label'] ?? 'Project'}
      >
        <SelectValue placeholder="Select a project" />
      </SelectTrigger>
      <SelectContent>
        {props.includeAll && (
          <>
            <SelectItem value={ALL}>All projects</SelectItem>
            <SelectSeparator />
          </>
        )}
        {(projects ?? []).map((project) => (
          <SelectItem key={project.id} value={String(project.id)}>
            {project.name}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  )
}
