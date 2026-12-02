import type { NoteSummaryResponse } from '@/hooks/useNotes'
import { sortNotes } from './noteFilters'

// Ranking behind the quick switcher.

// Whether every character of needle appears in text, in order ("qsw" matches
// "quick switcher").
function isSubsequence(needle: string, text: string): boolean {
  let index = 0
  for (const char of text) {
    if (char === needle[index]) index += 1
    if (index === needle.length) return true
  }
  return needle.length === 0
}

// Lower is better; null = no match.
function score(title: string, query: string): number | null {
  if (title === query) return 0
  if (title.startsWith(query)) return 1
  const at = title.indexOf(query)
  if (at > 0) {
    // A match at the start of a word outranks one in the middle of a word.
    return /[\s\-_/.(]/.test(title[at - 1]) ? 2 : 3
  }
  return isSubsequence(query, title) ? 4 : null
}

// The notes matching what was typed, best first.
//  - Nothing typed: every note, most recently viewed first.
//  - "#text": notes carrying a tag that contains text (just "#": any tag).
//  - Otherwise: case-insensitive title match — exact, then prefix, then
//    word start, then substring, then in-order characters (fuzzy).
export function rankNotes<T extends NoteSummaryResponse>(
  notes: T[],
  query: string,
): T[] {
  const needle = query.trim().toLowerCase()
  if (!needle) {
    return sortNotes(notes, 'viewed')
  }

  if (needle.startsWith('#')) {
    const tagNeedle = needle.replace(/^#+/, '')
    return sortNotes(
      notes.filter((note) =>
        note.tags.some((tag) => tag.toLowerCase().includes(tagNeedle)),
      ),
      'title',
    )
  }

  const scored: { note: T; score: number }[] = []
  for (const note of notes) {
    const noteScore = score(note.title.toLowerCase(), needle)
    if (noteScore !== null) scored.push({ note, score: noteScore })
  }
  return scored
    .sort(
      (a, b) =>
        a.score - b.score ||
        a.note.title.localeCompare(b.note.title, undefined, {
          sensitivity: 'accent',
        }),
    )
    .map((entry) => entry.note)
}
