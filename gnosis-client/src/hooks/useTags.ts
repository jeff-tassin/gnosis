import { useQuery } from '@tanstack/react-query'
import { apiFetch } from '@/lib/api'

// Mirrors TagResponse in ../gnosis-server/src/routes/api_schemas.py.
// tag has no leading '#'; note_count is the number of notes carrying it.
export interface TagResponse {
  tag: string
  note_count: number
}

// The server returns the user's tags in alphabetical order, optionally
// counting only the notes of one project.
function fetchTagList(projectId: number | null): Promise<TagResponse[]> {
  const query = projectId === null ? '' : `?project_id=${projectId}`
  return apiFetch(`/tags${query}`, { fallback: 'Failed to fetch tags' })
}

// Nested under the ['tags'] prefix so note mutations can refresh every
// project scope with one invalidation.
export function useTagList(projectId: number | null) {
  return useQuery({
    queryKey: ['tags', projectId],
    queryFn: () => fetchTagList(projectId),
  })
}
