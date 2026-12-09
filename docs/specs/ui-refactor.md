# UI Refactor — Spec

> **Planned behavior, not current behavior.** See [docs/README.md](../README.md).

Status: in progress · Epic: `gnosis-458` (Nav bar: `gnosis-458.1`, Side pane: `gnosis-458.2`) · PRs: jeff-tassin/gnosis#7 (merged), jeff-tassin/gnosis#9 ·
Figma: [Gnosis Nav Bar](https://www.figma.com/design/nn5ZCzag6WjRmFPXzE6NkF/Gnosis-Nav-Bar)

Started 2026-12-08. The Figma file has two pages, *Nav Bar Page* (`0:1`) and
*Side Pane* (`12:2810`). Section 1 covers the nav bar (frame `Nav Bar`, node
`4:2200`). Section 2 will cover the side pane.

This spec holds requirements and decisions only. The work is tracked in beads
under the epic named above.

---

## 1. Nav Bar

### 1.1 Summary

The app gets a full-width **top nav bar**, 64px tall, with the bee logo on the
left and every global control grouped on the right. The current sidebar header
(logo, search, new note), project picker and account footer move into that bar.
The sidebar keeps only the Notes/Tags tabs and the lists below them.

```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│ 🐝 Gnosis              [Project        ⌄] 📁⚙   (🔍 Find Note) (+ New Note)  (☑ TODO)  👤 Jeff │ ⌄ │
├───────────────┬──────────────────────────────────────────────────────────────────────┤
│ Notes | Tags  │                                                                      │
│ note list …   │  note viewer                                                         │
└───────────────┴──────────────────────────────────────────────────────────────────────┘
```

### 1.2 Current vs. design

| Element | Today (`components/layout/`) | Design |
|---|---|---|
| Layout | `AppShell` is a single row: `Sidebar` (w-72) and `<main>` | A column: `NavBar` (h-16, full width), then the row of sidebar and main |
| Logo | Sprout `favicon.svg` (24px) and "Gnosis" in `text-lg` semibold, at the top of the sidebar | **Bee** mark (36px, `gnosis_bee_dark_64.png`) and a larger "Gnosis" wordmark (~24px bold) whose **"G" is green**, at the left of the nav bar |
| Project picker | `ProjectSelect` (shadcn `Select`, placeholder "Select a project"), the full width of the sidebar | The same `Select`, restyled to a 228×32 trigger with the placeholder "Project", in the nav bar's right cluster |
| Manage projects | `ManageProjectsDialog` trigger (`FolderCog`, ghost icon) beside the picker | The same folder-cog icon (24px) beside the picker |
| Quick switcher | Icon-only ghost `Search` button in the sidebar header | **"Find Note"** labeled button with a search icon |
| New note | Icon-only ghost `Plus` button wrapped in `CreateNoteDialog` | **"New Note"** labeled button with a plus icon |
| TODO | — does not exist — | **"TODO"** labeled button with a list-checks icon: a **placeholder** for now |
| Account | Footer at the bottom of the sidebar: the name, then a `LogOut` icon button | A user icon, the first name, a vertical divider and a chevron, opening a **user menu** with Profile and Log out |
| Sidebar | Header, project row, tabs, list, footer | Tabs and list only. The *Side Pane* page may change it further (a later section) |

### 1.3 Functional requirements

- **NB-1** — Add `components/layout/NavBar.tsx`. Render it in `AppShell` above
  the sidebar/main row. `AppShell` becomes `flex h-full flex-col`, and the row
  below takes `min-h-0 flex-1`.
- **NB-2** — The logo block shows on the left: the bee mark
  (`gnosis_bee_dark_64.png`, shown at 36px) and the "Gnosis" wordmark with a
  green "G". It is not a link (D6).
- **NB-3** — The project picker moves from `Sidebar` to `NavBar`. It stays a
  shadcn `Select` (D2), with the placeholder "Project", and keeps its current
  behavior: it reads and writes `uiState.projectId`, and opening a note still
  switches it to that note's project. The fallback to the first project (the
  `useEffect` in `Sidebar`) moves with it, or into a shared hook, so it still
  runs. The new-note dialog uses the same `ProjectSelect`, so the placeholder
  change applies there too.
- **NB-4** — The manage-projects icon opens `ManageProjectsDialog`, unchanged.
- **NB-5** — **Find Note** opens the quick switcher (`setUiState({ quickSwitcherOpen: true })`).
  Its tooltip shows the shortcut (`⌘O` / `Ctrl+O`), and Ctrl/Cmd+O keeps working.
- **NB-6** — **New Note** opens `CreateNoteDialog`, unchanged.
- **NB-7** — **TODO** is a placeholder (D1). It is rendered as in the design but
  is disabled, with a "Coming soon" tooltip, so it doesn't look broken.
- **NB-8** — **User menu**: a user icon, `me.first_name ?? me.username`, a
  divider and a chevron. Clicking the user block opens a shadcn `dropdown-menu`
  (D3) with two items:
  - **Profile**, a placeholder that is disabled for now.
  - **Log out**, which calls `useLogout`, is disabled while that is pending, and
    keeps the `resetUiState` behavior.
- **NB-9** — Remove the header, the project row and the account footer from
  `Sidebar`. Keep the tabs and the `NoteList` / `TagList` panel.
- **NB-10** — Accessibility: give every control an accessible name. Icon-only
  controls (manage projects, user-menu chevron) get `aria-label`s. The nav bar
  is a `<header>` holding a `<nav>`. The tab order runs left to right.
- **NB-11** — The nav bar is responsive (D7). At every width down to a phone,
  every control stays reachable and the bar never causes horizontal scrolling.
- **NB-12** — Copy all the new artwork into `gnosis-server/static/`, where
  `favicon.svg` already lives and where both the server and the Vite dev proxy
  serve `/static/` from (D4). Source: `~/Desktop/assets`, which holds
  `gnosis_bee_dark.svg`, `gnosis_bee_dark_64.png`,
  `gnosis_honeycomb_bee_circle.svg` and
  `gnosis_honeycomb_transparent_bee.svg`. The favicon stays the sprout for now.

### 1.4 Visual specification (from the Figma variables)

The design is dark, matching the app's `class="dark"` default, and uses shadcn
**neutral** tokens. The app stays dark-only for now (D5).

| Token / property | Value | Notes |
|---|---|---|
| Bar height | 64px (`h-16`) | Bottom border `--border` (`#ffffff1a`) |
| Bar background | `--background` `#0a0a0a` | The app's zinc dark background is `oklch(0.141 0.005 285.8)`, nearly the same. Whether to switch to neutral is still to confirm (D5) |
| Horizontal padding | 24px left (`px-6`) | Right padding is also ~24px |
| Logo mark | 36×36 | `gnosis_bee_dark_64.png` (64px source, for sharp rendering on high-density screens). The wordmark sits 10px after the mark |
| Gap between right groups | ~30px | Picker group · Find/New · TODO · user |
| Gap between Find Note and New Note | 10px | |
| Find / New / TODO buttons | shadcn `Button` with **variant default (primary)** and **size xs**: 24px tall, 8px horizontal padding, 4px gap, 12px icons, text-xs (12/16) medium, radius 8 | Primary is `#fafafa` with `#171717` text. `button.tsx` already has the `xs` size |
| Project trigger | 228×32, radius 10, background `#ffffff0d`, border 1px `#ffffff26`, padding 4/4/10, text-sm, placeholder in `--muted-foreground` | The design calls it a combobox; it is built as a `Select` (D2) |
| Manage-projects icon | 24px, folder with a gear | Lucide `FolderCog`, as today |
| User block | 16px user icon, name in text-sm `--muted-foreground`, a 1px × 25px divider, a 24px ghost icon-xs chevron button | The design file uses Phosphor icons. Map them to Lucide `User` and `ChevronDown`, since Lucide is the project's icon set |
| Font | Inter, text-sm 14/20 | Check this against the app's current font stack |

### 1.5 Decisions

Each decision was a `decision` bead (`gnosis-458.1.1`–`.1.7`), now closed.
Points marked **To confirm** were left open and must be settled in the task
that needs them.

- **D1 — TODO button** (`gnosis-458.1.1`): a placeholder. A TODO feature will
  come in a later iteration.
- **D2 — Project picker** (`gnosis-458.1.2`): stays a shadcn `Select` rather than
  a searchable combobox, restyled to the 228×32 spec, with the placeholder
  "Project".
- **D3 — User menu** (`gnosis-458.1.3`): a shadcn `dropdown-menu` with **Profile**
  (a placeholder) and **Log out**.
  **To confirm:** whether the whole user block or only the chevron opens it.
  NB-8 assumes the whole block, since that is the larger click target.
- **D4 — Logo** (`gnosis-458.1.4`): the bee replaces the sprout as the app mark.
  Use `gnosis_bee_dark_64.png` in the nav bar ("dark" means it is meant for
  dark-themed UIs). The favicon is unchanged for now.
- **D5 — Theme** (`gnosis-458.1.5`): the app stays dark.
  **To confirm:** whether the dark tokens move from zinc to shadcn neutral
  (`#0a0a0a`), before that task changes the palette.
- **D6 — Logo click** (`gnosis-458.1.6`): the logo is not a link.
- **D7 — Narrow widths** (`gnosis-458.1.7`): the nav bar must be responsive.
  **To confirm:** the approach below ~900px, such as icon-only buttons or moving
  items into the user menu. That task proposes one before building it.

### 1.6 Out of scope

These are planned for later iterations and are not part of this epic:

- The TODO feature behind the TODO button.
- The Profile page behind the Profile menu item.
- Light themes. Themes will later be switched with a `data-theme` attribute;
  today the app hard-codes `class="dark"` on `<html>`. This is also why the
  artwork names carry a `_dark` suffix.
- Changing the favicon.

### 1.7 Implementation constraints

The task breakdown lives in beads. These constraints apply whichever way the
work is split:

- The project fallback effect in `Sidebar.tsx` (pick the first project when the
  remembered one is gone) must move with the picker. If it doesn't, a fresh
  login shows no project.
- `SWITCHER_SHORTCUT` moves from `Sidebar.tsx` to wherever Find Note is
  rendered.
- The nav bar needs the shadcn `dropdown-menu` primitive, which isn't installed
  yet.

### 1.8 Done when

- Every NB requirement is met.
- These work in the browser: switching projects, opening a note in another
  project, Find Note and Ctrl/Cmd+O, New Note, Manage Projects, the user menu
  and Log out, and the layout at narrow widths.
- `yarn build` passes.
- The root `CLAUDE.md` describes the nav bar as current behavior.

---

## 2. Side Pane

*To be written: Figma page `Side Pane` (`12:2810`).*
