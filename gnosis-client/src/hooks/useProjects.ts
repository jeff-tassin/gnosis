import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from '@/lib/api'

// Mirrors ProjectResponse in ../gnosis-server/src/routes/api_schemas.py
export interface ProjectResponse {
  id: number
  name: string
  note_count: number
  created_at: string
  updated_at: string | null
}

// Mirrors ProjectCreate / ProjectUpdate
export interface ProjectInput {
  name: string
}

// The project endpoints are scoped to the authenticated user via the session
// cookie. The server returns projects in alphabetical order.
function fetchProjectList(): Promise<ProjectResponse[]> {
  return apiFetch('/projects', { fallback: 'Failed to fetch projects' })
}

function createProject(data: ProjectInput): Promise<ProjectResponse> {
  return apiFetch('/projects', {
    method: 'POST',
    body: data,
    fallback: 'Failed to create project',
  })
}

function updateProject(
  projectId: number,
  data: ProjectInput,
): Promise<ProjectResponse> {
  return apiFetch(`/projects/${projectId}`, {
    method: 'PUT',
    body: data,
    fallback: 'Failed to rename project',
  })
}

function deleteProject(projectId: number): Promise<void> {
  return apiFetch(`/projects/${projectId}`, {
    method: 'DELETE',
    fallback: 'Failed to delete project',
  })
}

export function useProjectList() {
  return useQuery({
    queryKey: ['projects'],
    queryFn: fetchProjectList,
  })
}

export function useCreateProject() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: ProjectInput) => createProject(data),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['projects'] }),
  })
}

export function useUpdateProject() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      projectId,
      data,
    }: {
      projectId: number
      data: ProjectInput
    }) => updateProject(projectId, data),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['projects'] }),
  })
}

export function useDeleteProject() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (projectId: number) => deleteProject(projectId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['projects'] }),
  })
}
