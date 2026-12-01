import type { NoteSort } from '@/lib/uiState'
import type { NoteSummaryResponse } from '@/hooks/useNotes'
import type { TagResponse } from '@/hooks/useTags'

// Pure helpers behind the sidebar's note and tag lists.

// Whether a note's tag satisfies a tag filter. Tags are case-insensitive and
// hierarchical: filtering by "inbox" also matches "inbox/to-read".
export function tagMatches(noteTag: string, filter: string): boolean {
  const tag = noteTag.toLowerCase()
  const wanted = filter.toLowerCase()
  return tag === wanted || tag.startsWith(`${wanted}/`)
}

export interface NoteFilter {
  // null = all projects
  projectId: number | null
  // null = any tags (or none)
  tag: string | null
}

export function filterNotes<T extends NoteSummaryResponse>(
  notes: T[],
  { projectId, tag }: NoteFilter,
): T[] {
  return notes.filter(
    (note) =>
      (projectId === null || note.project_id === projectId) &&
      (tag === null || note.tags.some((noteTag) => tagMatches(noteTag, tag))),
  )
}

function compareTitles(a: NoteSummaryResponse, b: NoteSummaryResponse) {
  // sensitivity 'accent' = case-insensitive; the id keeps the order stable.
  return (
    a.title.localeCompare(b.title, undefined, { sensitivity: 'accent' }) ||
    a.id - b.id
  )
}

// 'title': case-insensitive alphabetical. 'viewed': most recently viewed
// first, never-viewed notes last (alphabetical among themselves).
export function sortNotes<T extends NoteSummaryResponse>(
  notes: T[],
  sort: NoteSort,
): T[] {
  const sorted = [...notes]
  if (sort === 'title') {
    return sorted.sort(compareTitles)
  }
  return sorted.sort((a, b) => {
    const viewedA = a.last_viewed_at ? Date.parse(a.last_viewed_at) : -Infinity
    const viewedB = b.last_viewed_at ? Date.parse(b.last_viewed_at) : -Infinity
    if (viewedA !== viewedB) return viewedB > viewedA ? 1 : -1
    return compareTitles(a, b)
  })
}

// Tag search: case-insensitive substring match; a leading '#' is ignored.
export function filterTags(tags: TagResponse[], query: string): TagResponse[] {
  const needle = query.trim().replace(/^#+/, '').toLowerCase()
  if (!needle) return tags
  return tags.filter((tag) => tag.tag.toLowerCase().includes(needle))
}
