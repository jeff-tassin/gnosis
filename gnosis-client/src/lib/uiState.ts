import { useSyncExternalStore } from 'react'

// Client-only view state shared by the sidebar, the note viewer, and the
// quick switcher. The durable choices (project, sort order, view mode) are
// kept in localStorage so they survive a reload.

export type NoteSort = 'title' | 'viewed'
export type NoteMode = 'edit' | 'live'
export type SidebarTab = 'notes' | 'tags'

export interface UiState {
  // The project shown in the sidebar; null only until the projects load
  // (or when the user has none).
  projectId: number | null
  sort: NoteSort
  mode: NoteMode
  // When set, the note list shows only notes carrying this tag.
  tag: string | null
  sidebarTab: SidebarTab
  quickSwitcherOpen: boolean
}

const STORAGE_KEY = 'gnosis-ui'

const DEFAULTS: UiState = {
  projectId: null,
  sort: 'title',
  mode: 'live',
  tag: null,
  sidebarTab: 'notes',
  quickSwitcherOpen: false,
}

function load(): UiState {
  try {
    const stored = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '{}')
    return {
      ...DEFAULTS,
      projectId: typeof stored.projectId === 'number' ? stored.projectId : null,
      sort: stored.sort === 'viewed' ? 'viewed' : 'title',
      mode: stored.mode === 'edit' ? 'edit' : 'live',
    }
  } catch {
    // No storage (or unparsable contents): start from the defaults.
    return DEFAULTS
  }
}

let state = load()
const listeners = new Set<() => void>()

export function setUiState(changes: Partial<UiState>) {
  state = { ...state, ...changes }
  try {
    const { projectId, sort, mode } = state
    localStorage.setItem(STORAGE_KEY, JSON.stringify({ projectId, sort, mode }))
  } catch {
    // Storage unavailable; the state still applies for this page load.
  }
  listeners.forEach((listener) => listener())
}

// Back to the defaults — used on logout so nothing carries over to the next
// user of this browser.
export function resetUiState() {
  setUiState(DEFAULTS)
}

function subscribe(listener: () => void) {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

export function useUiState(): UiState {
  return useSyncExternalStore(subscribe, () => state)
}
