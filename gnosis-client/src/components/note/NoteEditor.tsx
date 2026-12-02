import * as React from 'react'
import { useRef, useState } from 'react'
import { useNoteList } from '@/hooks/useNotes'
import { cn } from '@/lib/utils'

// The text typed after an unclosed "[[" at the cursor, or null when the cursor
// is not inside a wikilink being typed.
const OPEN_WIKILINK_RE = /\[\[([^[\]\n|]*)$/

function wikilinkQueryAt(text: string, cursor: number): string | null {
  const match = OPEN_WIKILINK_RE.exec(text.slice(0, cursor))
  return match ? match[1] : null
}

interface NoteEditorProps {
  value: string
  onChange: (value: string) => void
  placeholder?: string
  className?: string
}

// Edit-mode view: the raw markdown in a plain-text editor, with [[wikilink]]
// autocomplete — typing "[[" pops up matching note titles; Enter/Tab or a
// click inserts the completed link.
export function NoteEditor({
  value,
  onChange,
  placeholder = 'Write markdown here. Link to another note with [[Note Title]], tag with #tag.',
  className,
}: NoteEditorProps) {
  const textareaRef = useRef<HTMLTextAreaElement>(null)
  const { data: notes } = useNoteList()
  const [query, setQuery] = useState<string | null>(null)
  const [selectedIndex, setSelectedIndex] = useState(0)

  const suggestions =
    query === null
      ? []
      : (notes ?? [])
          .filter((note) =>
            note.title.toLowerCase().includes(query.trim().toLowerCase()),
          )
          .slice(0, 8)

  const syncQuery = (el: HTMLTextAreaElement) => {
    setQuery(wikilinkQueryAt(el.value, el.selectionStart))
    setSelectedIndex(0)
  }

  const insertSuggestion = (title: string) => {
    const el = textareaRef.current
    if (!el) return
    const cursor = el.selectionStart
    const before = el.value
      .slice(0, cursor)
      // A replacer function, so a '$' in the title is inserted literally.
      .replace(OPEN_WIKILINK_RE, () => `[[${title}]]`)
    let after = el.value.slice(cursor)
    // If the closing brackets were already typed, don't duplicate them.
    if (after.startsWith(']]')) after = after.slice(2)
    onChange(before + after)
    setQuery(null)
    requestAnimationFrame(() => {
      el.focus()
      el.setSelectionRange(before.length, before.length)
    })
  }

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (suggestions.length === 0) return
    if (e.key === 'ArrowDown') {
      e.preventDefault()
      setSelectedIndex((i) => (i + 1) % suggestions.length)
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      setSelectedIndex((i) => (i - 1 + suggestions.length) % suggestions.length)
    } else if (e.key === 'Enter' || e.key === 'Tab') {
      e.preventDefault()
      insertSuggestion(suggestions[selectedIndex].title)
    } else if (e.key === 'Escape') {
      setQuery(null)
    }
  }

  return (
    <div className="relative flex min-h-0 flex-1 flex-col">
      <textarea
        ref={textareaRef}
        value={value}
        onChange={(e) => {
          onChange(e.target.value)
          syncQuery(e.target)
        }}
        onKeyDown={handleKeyDown}
        onClick={(e) => syncQuery(e.currentTarget)}
        onBlur={() => setQuery(null)}
        placeholder={placeholder}
        aria-label="Note markdown"
        spellCheck
        className={cn(
          'min-h-0 flex-1 resize-none bg-transparent font-mono text-sm leading-relaxed outline-none placeholder:text-muted-foreground',
          className,
        )}
      />
      {suggestions.length > 0 && (
        <div className="absolute bottom-3 left-3 z-10 w-72 overflow-hidden rounded-md border bg-popover text-popover-foreground shadow-md">
          <p className="border-b px-3 py-1.5 text-xs text-muted-foreground">
            Link to a note
          </p>
          {suggestions.map((suggestion, i) => (
            <button
              key={suggestion.id}
              type="button"
              className={cn(
                'block w-full truncate px-3 py-1.5 text-left text-sm',
                i === selectedIndex && 'bg-accent text-accent-foreground',
              )}
              // onMouseDown so the click wins over the textarea's onBlur.
              onMouseDown={(e) => {
                e.preventDefault()
                insertSuggestion(suggestion.title)
              }}
            >
              {suggestion.title}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
