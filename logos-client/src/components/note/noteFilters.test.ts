import { describe, expect, it } from 'vitest'
import { filterNotes, filterTags, sortNotes, tagMatches } from './noteFilters'
import type { NoteSummaryResponse } from '@/hooks/useNotes'

function note(
  id: number,
  title: string,
  overrides: Partial<NoteSummaryResponse> = {},
): NoteSummaryResponse {
  return {
    id,
    title,
    project_id: 1,
    tags: [],
    last_viewed_at: null,
    created_at: '2026-01-01T00:00:00Z',
    updated_at: null,
    ...overrides,
  }
}

const titles = (notes: NoteSummaryResponse[]) => notes.map((n) => n.title)

describe('sortNotes', () => {
  it('sorts by title case-insensitively', () => {
    const notes = [note(1, 'banana'), note(2, 'Cherry'), note(3, 'apple'), note(4, 'Apple pie')]
    expect(titles(sortNotes(notes, 'title'))).toEqual([
      'apple',
      'Apple pie',
      'banana',
      'Cherry',
    ])
  })

  it('sorts by most recently viewed, never-viewed notes last', () => {
    const notes = [
      note(1, 'Old', { last_viewed_at: '2026-01-01T10:00:00Z' }),
      note(2, 'zeta never'),
      note(3, 'New', { last_viewed_at: '2026-03-01T10:00:00Z' }),
      note(4, 'Alpha never'),
    ]
    expect(titles(sortNotes(notes, 'viewed'))).toEqual([
      'New',
      'Old',
      'Alpha never',
      'zeta never',
    ])
  })

  it('does not mutate its input', () => {
    const notes = [note(1, 'b'), note(2, 'a')]
    sortNotes(notes, 'title')
    expect(titles(notes)).toEqual(['b', 'a'])
  })
})

describe('tagMatches', () => {
  it('matches case-insensitively', () => {
    expect(tagMatches('Inbox', 'inbox')).toBe(true)
  })

  it('matches nested tags under the filter, but not the reverse', () => {
    expect(tagMatches('inbox/to-read', 'inbox')).toBe(true)
    expect(tagMatches('inbox', 'inbox/to-read')).toBe(false)
  })

  it('does not match on a shared prefix alone', () => {
    expect(tagMatches('inboxes', 'inbox')).toBe(false)
  })
})

describe('filterNotes', () => {
  const notes = [
    note(1, 'A', { project_id: 1, tags: ['work'] }),
    note(2, 'B', { project_id: 2, tags: ['work/urgent'] }),
    note(3, 'C', { project_id: 2 }),
  ]

  it('keeps everything with no filter', () => {
    expect(filterNotes(notes, { projectId: null, tag: null })).toHaveLength(3)
  })

  it('filters by project', () => {
    expect(titles(filterNotes(notes, { projectId: 2, tag: null }))).toEqual(['B', 'C'])
  })

  it('filters by tag, including nested tags', () => {
    expect(titles(filterNotes(notes, { projectId: null, tag: 'work' }))).toEqual(['A', 'B'])
  })

  it('combines project and tag', () => {
    expect(titles(filterNotes(notes, { projectId: 2, tag: 'WORK' }))).toEqual(['B'])
  })
})

describe('filterTags', () => {
  const tags = [
    { tag: 'inbox', note_count: 2 },
    { tag: 'inbox/to-read', note_count: 1 },
    { tag: 'Work', note_count: 3 },
  ]

  it('returns every tag for an empty query', () => {
    expect(filterTags(tags, '  ')).toEqual(tags)
    expect(filterTags(tags, '#')).toEqual(tags)
  })

  it('matches substrings case-insensitively, ignoring a leading #', () => {
    expect(filterTags(tags, 'wor').map((t) => t.tag)).toEqual(['Work'])
    expect(filterTags(tags, '#READ').map((t) => t.tag)).toEqual(['inbox/to-read'])
  })
})
