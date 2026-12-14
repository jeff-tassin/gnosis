// Sends the saves of one note one at a time, and keeps this tab from
// conflicting with itself.
//
// Every save names the version it is based on, and the server rejects any
// other version than the note's current one. A caller can hold a version
// this tab has already saved over: a rename or the leave-the-note save sent
// while an autosave is still in flight, or a note reopened from the cache
// before its last save came back. Such a save is this tab's own next edit,
// not a conflict, so it is sent based on the version this tab's last save
// produced. A version this tab never saved over is sent as given, and the
// server decides.

interface Versioned {
  version: number
}

interface NoteSaves {
  // Settles when the note's last queued save has; never rejects.
  tail: Promise<void>
  // The versions this tab's saves were based on, and what the last one produced.
  superseded: Set<number>
  latest: number | null
}

export function createNoteSaveQueue<
  TData extends Versioned,
  TSaved extends Versioned,
>(send: (noteId: number, data: TData) => Promise<TSaved>) {
  const notes = new Map<number, NoteSaves>()

  return function save(noteId: number, data: TData): Promise<TSaved> {
    let saves = notes.get(noteId)
    if (!saves) {
      saves = { tail: Promise.resolve(), superseded: new Set(), latest: null }
      notes.set(noteId, saves)
    }
    const state = saves
    const result = state.tail.then(async () => {
      const version =
        state.latest !== null && state.superseded.has(data.version)
          ? state.latest
          : data.version
      const saved = await send(noteId, { ...data, version })
      state.superseded.add(version)
      state.latest = saved.version
      return saved
    })
    state.tail = result.then(
      () => undefined,
      () => undefined,
    )
    return result
  }
}
