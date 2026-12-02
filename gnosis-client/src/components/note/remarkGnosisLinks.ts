import type { Link, Parent, PhrasingContent, Root } from 'mdast'

// A remark plugin that turns Gnosis's two custom inline syntaxes — [[wikilinks]]
// and #tags — into ordinary link nodes with sentinel hrefs, which the
// NoteMarkdown anchor renderer intercepts. It works on the parsed markdown
// tree's text nodes, so occurrences inside code spans, fenced code blocks, and
// existing links are left alone.

export const WIKILINK_HREF_PREFIX = '#wikilink:'
export const TAG_HREF_PREFIX = '#tag:'

// Alternative 1: [[Target]] or [[Target|alias]]. The target may not contain
// brackets, a pipe, or a line break.
// Alternative 2: a tag — '#' at the start of the text or after whitespace,
// then letters, digits, underscores, or hyphens, with '/' separating nested
// levels. Mirrors _TAG_PATTERN in ../gnosis-server/src/notes/NoteService.py.
const TOKEN_RE =
  /\[\[([^[\]|\n]+)(?:\|([^[\]\n]*))?\]\]|(?<!\S)#([\p{L}\p{N}_-]+(?:\/[\p{L}\p{N}_-]+)*)/gu

// As in Obsidian, a tag needs at least one non-numeric character: '#1984' is
// plain text.
function isValidTag(tag: string): boolean {
  return !/^[\d/]+$/.test(tag)
}

function link(url: string, text: string): Link {
  return { type: 'link', url, children: [{ type: 'text', value: text }] }
}

// Split one run of text into text and link nodes.
export function splitGnosisLinks(value: string): PhrasingContent[] {
  const nodes: PhrasingContent[] = []
  let textStart = 0

  for (const match of value.matchAll(TOKEN_RE)) {
    const [whole, target, alias, tag] = match
    let node: Link
    if (tag !== undefined) {
      if (!isValidTag(tag)) continue
      node = link(`${TAG_HREF_PREFIX}${encodeURIComponent(tag)}`, `#${tag}`)
    } else {
      const title = target.trim()
      if (!title) continue
      node = link(
        `${WIKILINK_HREF_PREFIX}${encodeURIComponent(title)}`,
        alias?.trim() || title,
      )
    }
    if (match.index > textStart) {
      nodes.push({ type: 'text', value: value.slice(textStart, match.index) })
    }
    nodes.push(node)
    textStart = match.index + whole.length
  }

  if (textStart < value.length) {
    nodes.push({ type: 'text', value: value.slice(textStart) })
  }
  return nodes
}

function transform(parent: Parent) {
  parent.children = parent.children.flatMap((child): Parent['children'] => {
    if (child.type === 'text') {
      return splitGnosisLinks(child.value)
    }
    // Text that is already a link stays one link.
    if (child.type !== 'link' && child.type !== 'linkReference') {
      if ('children' in child) transform(child)
    }
    return [child]
  })
}

export function remarkGnosisLinks() {
  return (tree: Root) => transform(tree)
}

// The wikilink title or tag a sentinel href stands for, or null for an
// ordinary href.
export function parseGnosisHref(
  href: string | undefined,
): { kind: 'wikilink' | 'tag'; value: string } | null {
  if (href?.startsWith(WIKILINK_HREF_PREFIX)) {
    return {
      kind: 'wikilink',
      value: decodeURIComponent(href.slice(WIKILINK_HREF_PREFIX.length)),
    }
  }
  if (href?.startsWith(TAG_HREF_PREFIX)) {
    return {
      kind: 'tag',
      value: decodeURIComponent(href.slice(TAG_HREF_PREFIX.length)),
    }
  }
  return null
}
