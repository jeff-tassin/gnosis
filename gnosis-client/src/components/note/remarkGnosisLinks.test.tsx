import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import ReactMarkdown from 'react-markdown'
import {
  parseGnosisHref,
  remarkGnosisLinks,
  splitGnosisLinks,
} from './remarkGnosisLinks'

// [text, href] of every link the markdown renders to.
function links(markdown: string): [string, string][] {
  const html = renderToStaticMarkup(
    <ReactMarkdown remarkPlugins={[remarkGnosisLinks]}>{markdown}</ReactMarkdown>,
  )
  return [...html.matchAll(/<a href="([^"]*)">([^<]*)<\/a>/g)].map((m) => [
    m[2],
    m[1],
  ])
}

describe('splitGnosisLinks', () => {
  it('leaves plain text as a single text node', () => {
    expect(splitGnosisLinks('nothing special')).toEqual([
      { type: 'text', value: 'nothing special' },
    ])
  })

  it('keeps the text around a wikilink', () => {
    expect(splitGnosisLinks('see [[Armbar]] today')).toEqual([
      { type: 'text', value: 'see ' },
      {
        type: 'link',
        url: '#wikilink:Armbar',
        children: [{ type: 'text', value: 'Armbar' }],
      },
      { type: 'text', value: ' today' },
    ])
  })
})

describe('wikilinks', () => {
  it('links a plain wikilink to its title', () => {
    expect(links('see [[Project Plan]]')).toEqual([
      ['Project Plan', '#wikilink:Project%20Plan'],
    ])
  })

  it('uses the alias as the link text', () => {
    expect(links('[[Project Plan|the plan]]')).toEqual([
      ['the plan', '#wikilink:Project%20Plan'],
    ])
  })

  it('trims the target and falls back to it when the alias is empty', () => {
    expect(links('[[ Plan |]]')).toEqual([['Plan', '#wikilink:Plan']])
  })

  it('links every occurrence', () => {
    expect(links('[[A]] and [[B]]')).toEqual([
      ['A', '#wikilink:A'],
      ['B', '#wikilink:B'],
    ])
  })

  it('works inside headings, emphasis, and list items', () => {
    expect(links('# About [[A]]\n\n*see [[B]]*\n\n- item [[C]]')).toEqual([
      ['A', '#wikilink:A'],
      ['B', '#wikilink:B'],
      ['C', '#wikilink:C'],
    ])
  })

  it('leaves unbalanced or empty brackets alone', () => {
    expect(links('[[not closed and [[ ]]')).toEqual([])
  })

  it('round-trips titles with special characters', () => {
    const [[text, href]] = links('[[Guard & Sweep 100%]]')
    expect(text).toBe('Guard &amp; Sweep 100%')
    expect(parseGnosisHref(href)).toEqual({
      kind: 'wikilink',
      value: 'Guard & Sweep 100%',
    })
  })
})

describe('tags', () => {
  it('links a tag', () => {
    expect(links('filed under #inbox today')).toEqual([['#inbox', '#tag:inbox']])
  })

  it('supports nested tags, hyphens, underscores, and non-ASCII letters', () => {
    expect(links('#inbox/to-read #snake_case #café').map(([text]) => text)).toEqual([
      '#inbox/to-read',
      '#snake_case',
      '#café',
    ])
  })

  it('requires a non-numeric character', () => {
    expect(links('#1984 and #y1984').map(([text]) => text)).toEqual(['#y1984'])
  })

  it('ignores # inside words and URLs', () => {
    expect(links('foo#bar and C#sharp')).toEqual([])
    expect(links('<https://x.test/page#section>')).toEqual([
      ['https://x.test/page#section', 'https://x.test/page#section'],
    ])
  })

  it('does not treat headings as tags', () => {
    expect(links('# Heading\n\n## Another')).toEqual([])
  })

  it('ends the tag at punctuation', () => {
    expect(links('done with #chores.')).toEqual([['#chores', '#tag:chores']])
  })
})

describe('code and existing links', () => {
  it('ignores wikilinks and tags in inline code', () => {
    expect(links('use `[[Not A Link]]` and `#not-a-tag`')).toEqual([])
  })

  it('ignores wikilinks and tags in fenced code blocks', () => {
    expect(links('```python\n#comment\nx = "[[nope]]"\n```\n\n#real')).toEqual([
      ['#real', '#tag:real'],
    ])
  })

  it('leaves the text of an ordinary link alone', () => {
    expect(links('[the #hash story](https://x.test)')).toEqual([
      ['the #hash story', 'https://x.test'],
    ])
  })
})

describe('parseGnosisHref', () => {
  it('returns null for ordinary hrefs', () => {
    expect(parseGnosisHref('https://x.test')).toBeNull()
    expect(parseGnosisHref('#section')).toBeNull()
    expect(parseGnosisHref(undefined)).toBeNull()
  })

  it('decodes tags', () => {
    expect(parseGnosisHref('#tag:inbox%2Fto-read')).toEqual({
      kind: 'tag',
      value: 'inbox/to-read',
    })
  })
})
