import { describe, expect, it } from 'vitest'
import { rankNotes } from './quickSwitcherMatch'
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

describe('rankNotes', () => {
  it('lists recently viewed notes first when nothing is typed', () => {
    const notes = [
      note(1, 'Never'),
      note(2, 'Earlier', { last_viewed_at: '2026-01-01T00:00:00Z' }),
      note(3, 'Latest', { last_viewed_at: '2026-02-01T00:00:00Z' }),
    ]
    expect(titles(rankNotes(notes, '  '))).toEqual(['Latest', 'Earlier', 'Never'])
  })

  it('ranks exact, prefix, word-start, substring, then fuzzy matches', () => {
    const notes = [
      note(1, 'Pygmalion notes'), // fuzzy: n-o-t-e
      note(2, 'Keynote ideas'), // substring inside a word
      note(3, 'Meeting note'), // word start
      note(4, 'Notebook'), // prefix
      note(5, 'note'), // exact
      note(6, 'Unrelated'),
    ]
    expect(titles(rankNotes(notes, 'Note'))).toEqual([
      'note',
      'Notebook',
      'Meeting note',
      'Pygmalion notes',
      'Keynote ideas',
    ])
  })

  it('matches characters in order for fuzzy queries', () => {
    const notes = [note(1, 'Quick Switcher'), note(2, 'Switch quickly')]
    expect(titles(rankNotes(notes, 'qsw'))).toEqual(['Quick Switcher'])
  })

  it('returns nothing when no title matches', () => {
    expect(rankNotes([note(1, 'Alpha')], 'zzz')).toEqual([])
  })

  it('searches tags when the query starts with #', () => {
    const notes = [
      note(1, 'Zed', { tags: ['work/urgent'] }),
      note(2, 'Alpha', { tags: ['Work'] }),
      note(3, 'Untagged work note'),
    ]
    expect(titles(rankNotes(notes, '#work'))).toEqual(['Alpha', 'Zed'])
    expect(titles(rankNotes(notes, '#urg'))).toEqual(['Zed'])
    // A bare '#' lists every tagged note.
    expect(titles(rankNotes(notes, '#'))).toEqual(['Alpha', 'Zed'])
  })
})
