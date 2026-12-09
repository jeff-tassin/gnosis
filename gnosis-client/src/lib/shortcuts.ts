// Keyboard shortcut labels, shown in tooltips next to the controls they open.
const IS_MAC = /Mac|iPhone|iPad/.test(navigator.platform)

// Ctrl/Cmd+O opens the quick switcher (handled in AppShell).
export const SWITCHER_SHORTCUT = IS_MAC ? '⌘O' : 'Ctrl+O'
