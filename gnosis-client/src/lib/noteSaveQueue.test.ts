import { describe, expect, it } from 'vitest'
import { createNoteSaveQueue } from './noteSaveQueue'

interface Save {
  note: string
  version: number
}

// A stand-in for the server: one note per id, rejecting a save whose base
// version is not the current one. Each send waits for release() so tests
// control when a save comes back.
function fakeServer() {
  const versions = new Map<number, number>()
  const sent: { noteId: number; data: Save }[] = []
  const waiting: (() => void)[] = []
  const send = async (noteId: number, data: Save): Promise<Save> => {
    sent.push({ noteId, data })
    await new Promise<void>((resolve) => waiting.push(resolve))
    const current = versions.get(noteId) ?? 1
    if (data.version !== current) throw new Error('stale')
    versions.set(noteId, current + 1)
    return { note: data.note, version: current + 1 }
  }
  return {
    send,
    sent,
    versions,
    // Lets the save that is out come back. The pauses let the queue send
    // it first, and hand over to the next one afterwards.
    release: async () => {
      await new Promise((resolve) => setTimeout(resolve))
      waiting.shift()?.()
      await new Promise((resolve) => setTimeout(resolve))
    },
  }
}

describe('createNoteSaveQueue', () => {
  it('sends a save with the version it was given', async () => {
    const server = fakeServer()
    const save = createNoteSaveQueue(server.send)
    const result = save(7, { note: 'a', version: 1 })
    await server.release()
    expect(await result).toEqual({ note: 'a', version: 2 })
    expect(server.sent).toEqual([{ noteId: 7, data: { note: 'a', version: 1 } }])
  })

  it('holds a save back until the one before it has settled', async () => {
    const server = fakeServer()
    const save = createNoteSaveQueue(server.send)
    save(7, { note: 'a', version: 1 })
    save(7, { note: 'ab', version: 1 })
    await Promise.resolve()
    expect(server.sent).toHaveLength(1)
    await server.release()
    expect(server.sent).toHaveLength(2)
  })

  it('bases a save queued behind another on the version that one produced', async () => {
    const server = fakeServer()
    const save = createNoteSaveQueue(server.send)
    // Three saves sent from version 1 before any came back: an autosave,
    // a rename, and the save on leaving the note.
    const first = save(7, { note: 'a', version: 1 })
    const second = save(7, { note: 'ab', version: 1 })
    const third = save(7, { note: 'abc', version: 1 })
    await server.release()
    await server.release()
    await server.release()
    expect((await first).version).toBe(2)
    expect((await second).version).toBe(3)
    expect(await third).toEqual({ note: 'abc', version: 4 })
    expect(server.sent.map((s) => s.data.version)).toEqual([1, 2, 3])
  })

  it('still knows a version was saved over after the queue has emptied', async () => {
    const server = fakeServer()
    const save = createNoteSaveQueue(server.send)
    const first = save(7, { note: 'a', version: 1 })
    await server.release()
    await first
    // The note view reopened from the cache before the save came back
    // still holds version 1.
    const second = save(7, { note: 'ab', version: 1 })
    await server.release()
    expect((await second).version).toBe(3)
  })

  it('leaves a version it never saved over for the server to reject', async () => {
    const server = fakeServer()
    const save = createNoteSaveQueue(server.send)
    const first = save(7, { note: 'a', version: 1 })
    await server.release()
    await first
    // Another tab saved: the note is at version 3, this tab holds 2.
    server.versions.set(7, 3)
    const second = save(7, { note: 'ab', version: 2 })
    await server.release()
    await expect(second).rejects.toThrow('stale')
    expect(server.sent[1].data.version).toBe(2)
  })

  it('keeps going after a failed save, without adopting its version', async () => {
    const server = fakeServer()
    const save = createNoteSaveQueue(server.send)
    const rejected = save(7, { note: 'a', version: 5 })
    const rejection = expect(rejected).rejects.toThrow('stale')
    const next = save(7, { note: 'ab', version: 1 })
    await server.release()
    await rejection
    await server.release()
    expect((await next).version).toBe(2)
    // A later save from the rejected version is still rejected.
    const again = save(7, { note: 'abc', version: 5 })
    await server.release()
    await expect(again).rejects.toThrow('stale')
  })

  it('accepts the version loaded when a conflict is resolved', async () => {
    const server = fakeServer()
    const save = createNoteSaveQueue(server.send)
    const first = save(7, { note: 'a', version: 1 })
    await server.release()
    await first
    server.versions.set(7, 9)
    const keepMine = save(7, { note: 'mine', version: 9 })
    await server.release()
    expect((await keepMine).version).toBe(10)
    // And 9 is now a version this tab has saved over.
    const next = save(7, { note: 'mine!', version: 9 })
    await server.release()
    expect((await next).version).toBe(11)
  })

  it('queues each note separately', async () => {
    const server = fakeServer()
    const save = createNoteSaveQueue(server.send)
    save(7, { note: 'a', version: 1 })
    save(8, { note: 'b', version: 1 })
    await Promise.resolve()
    expect(server.sent.map((s) => s.noteId)).toEqual([7, 8])
  })
})
