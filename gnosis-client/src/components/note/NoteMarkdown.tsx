import ReactMarkdown from 'react-markdown'
import rehypeHighlight from 'rehype-highlight'
import { useNoteLookup } from '@/hooks/useNotes'
import { setUiState } from '@/lib/uiState'
import { cn } from '@/lib/utils'
import { parseGnosisHref, remarkGnosisLinks } from './remarkGnosisLinks'
import { useOpenWikiLink } from './wikilinks'

interface NoteMarkdownProps {
  text: string
  // The project of the note being rendered; notes created by following an
  // unresolved wikilink go here.
  projectId: number
  className?: string
}

// Live-mode renderer: CommonMark (headings, paragraphs, emphasis, lists,
// links) with syntax-highlighted fenced code blocks, [[wikilinks]] that open
// (or create) the named note, and #tags that filter the note list. Images
// are not supported yet, so image syntax renders nothing.
export function NoteMarkdown({ text, projectId, className }: NoteMarkdownProps) {
  const findNote = useNoteLookup()
  const openWikiLink = useOpenWikiLink(projectId)

  return (
    <div
      className={cn(
        'prose prose-zinc dark:prose-invert max-w-none prose-pre:border',
        className,
      )}
    >
      <ReactMarkdown
        remarkPlugins={[remarkGnosisLinks]}
        rehypePlugins={[rehypeHighlight]}
        disallowedElements={['img']}
        components={{
          a: ({ href, children }) => {
            const gnosisLink = parseGnosisHref(href)
            if (gnosisLink?.kind === 'wikilink') {
              const title = gnosisLink.value
              const exists = findNote(title) !== undefined
              return (
                <a
                  href={href}
                  title={exists ? title : `Create "${title}"`}
                  className={cn(
                    'cursor-pointer font-normal text-violet-400 no-underline hover:underline',
                    !exists && 'text-violet-400/60',
                  )}
                  onClick={(e) => {
                    e.preventDefault()
                    void openWikiLink(title)
                  }}
                >
                  {children}
                </a>
              )
            }
            if (gnosisLink?.kind === 'tag') {
              const tag = gnosisLink.value
              return (
                <a
                  href={href}
                  title={`Show notes tagged #${tag}`}
                  className="cursor-pointer rounded-full bg-violet-500/20 px-2 py-0.5 text-[0.875em] font-normal text-violet-200 no-underline hover:bg-violet-500/30"
                  onClick={(e) => {
                    e.preventDefault()
                    setUiState({ tag, sidebarTab: 'notes' })
                  }}
                >
                  {children}
                </a>
              )
            }
            return (
              <a href={href} target="_blank" rel="noopener noreferrer">
                {children}
              </a>
            )
          },
        }}
      >
        {text}
      </ReactMarkdown>
    </div>
  )
}
