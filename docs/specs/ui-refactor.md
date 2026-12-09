# UI Refactor — Spec

> **Planned behavior, not current behavior.** See [docs/README.md](../README.md).

Status: draft · Epic: *not created yet* · PR: jeff-tassin/gnosis#6 ·
Figma: [Gnosis Nav Bar](https://www.figma.com/design/nn5ZCzag6WjRmFPXzE6NkF/Gnosis-Nav-Bar)

Started 2026-12-08. The Figma file has two pages, *Nav Bar Page* (`0:1`) and
*Side Pane* (`12:2810`). Section 1 covers the nav bar (frame `Nav Bar`, node
`4:2200`). Section 2 will cover the side pane.

This spec holds requirements and decisions only. The work is tracked in beads
under the epic named above.

---

## 1. Nav Bar

### 1.1 Summary

The app gets a full-width **top nav bar**, 64px tall, with the logo on the left
and every global control grouped on the right. The current sidebar header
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
| Logo | Sprout `favicon.svg` (24px) and "Gnosis" in `text-lg` semibold, at the top of the sidebar | **Bee** mark (36px) and a larger "Gnosis" wordmark (~24px bold) whose **"G" is green**, at the left of the nav bar |
| Project picker | `ProjectSelect` (shadcn `Select`, placeholder "Select a project"), the full width of the sidebar | A 228×32 combobox-style trigger, placeholder "Project", in the nav bar's right cluster |
| Manage projects | `ManageProjectsDialog` trigger (`FolderCog`, ghost icon) beside the picker | The same folder-cog icon (24px) beside the picker |
| Quick switcher | Icon-only ghost `Search` button in the sidebar header | **"Find Note"** labeled button with a search icon |
| New note | Icon-only ghost `Plus` button wrapped in `CreateNoteDialog` | **"New Note"** labeled button with a plus icon |
| TODO | — does not exist — | **"TODO"** labeled button with a list-checks icon (**new**, see Q1) |
| Account | Footer at the bottom of the sidebar: the name, then a `LogOut` icon button | A user icon, the first name, a vertical divider and a chevron button that opens a **user menu** (see Q3) |
| Sidebar | Header, project row, tabs, list, footer | Tabs and list only. The *Side Pane* page may change it further (a later section) |

### 1.3 Functional requirements

- **NB-1** — Add `components/layout/NavBar.tsx`. Render it in `AppShell` above
  the sidebar/main row. `AppShell` becomes `flex h-full flex-col`, and the row
  below takes `min-h-0 flex-1`.
- **NB-2** — The logo block (mark and wordmark) shows on the left. Clicking it
  does nothing (see Q6).
- **NB-3** — The project picker moves from `Sidebar` to `NavBar` and keeps its
  current behavior: it reads and writes `uiState.projectId`, and opening a note
  still switches it to that note's project. The fallback to the first project
  (the `useEffect` in `Sidebar`) moves with it, or into a shared hook, so it
  still runs.
- **NB-4** — The manage-projects icon opens `ManageProjectsDialog`, unchanged.
- **NB-5** — **Find Note** opens the quick switcher (`setUiState({ quickSwitcherOpen: true })`).
  Its tooltip shows the shortcut (`⌘O` / `Ctrl+O`), and Ctrl/Cmd+O keeps working.
- **NB-6** — **New Note** opens `CreateNoteDialog`, unchanged.
- **NB-7** — **TODO**: behavior to be defined (Q1). Don't ship a dead button.
  Either hide it until it is defined, or build the agreed feature.
- **NB-8** — **User menu**: a user icon, `me.first_name ?? me.username`, a
  divider and a chevron. Clicking the chevron (or the whole block, see Q3) opens
  a dropdown with at least **Log out**, which calls `useLogout`, is disabled
  while that is pending, and keeps the `resetUiState` behavior.
- **NB-9** — Remove the header, the project row and the account footer from
  `Sidebar`. Keep the tabs and the `NoteList` / `TagList` panel.
- **NB-10** — Accessibility: give every control an accessible name. Icon-only
  controls (manage projects, user-menu chevron) get `aria-label`s. The nav bar
  is a `<header>` holding a `<nav>`. The tab order runs left to right.

### 1.4 Visual specification (from the Figma variables)

The design is dark, matching the app's `class="dark"` default, and uses shadcn
**neutral** tokens.

| Token / property | Value | Notes |
|---|---|---|
| Bar height | 64px (`h-16`) | Bottom border `--border` (`#ffffff1a`) |
| Bar background | `--background` `#0a0a0a` | The app's zinc dark background is `oklch(0.141 0.005 285.8)`, nearly the same (Q5) |
| Horizontal padding | 24px left (`px-6`) | Right padding is also ~24px |
| Logo mark | 36×36 | The wordmark sits 10px after the mark |
| Gap between right groups | ~30px | Picker group · Find/New · TODO · user |
| Gap between Find Note and New Note | 10px | |
| Find / New / TODO buttons | shadcn `Button` with **variant default (primary)** and **size xs**: 24px tall, 8px horizontal padding, 4px gap, 12px icons, text-xs (12/16) medium, radius 8 | Primary is `#fafafa` with `#171717` text. If `button.tsx` lacks the `xs` size, add it |
| Project trigger | 228×32, radius 10, background `#ffffff0d`, border 1px `#ffffff26`, padding 4/4/10, text-sm, placeholder in `--muted-foreground` | Called "combobox" in the design (Q2) |
| Manage-projects icon | 24px, folder with a gear | Lucide `FolderCog`, as today |
| User block | 16px user icon, name in text-sm `--muted-foreground`, a 1px × 25px divider, a 24px ghost icon-xs chevron button | The design file uses Phosphor icons. Map them to Lucide `User` and `ChevronDown`, since Lucide is the project's icon set |
| Font | Inter, text-sm 14/20 | Check this against the app's current font stack |

### 1.5 Open questions

Each question becomes a `decision` bead. When one is answered, replace the
question here with the decision and its reason.

- **Q1 — TODO button.** What should it do? There is no TODO feature in the
  product rules or the data model. Possible meanings: notes carrying a `#todo`
  tag (a tag filter, no backend changes), a task list collected from `- [ ]`
  checkboxes (needs task-list markdown support), or a placeholder for later.
- **Q2 — Project picker.** Should it become a *searchable* combobox (type to
  filter), or stay a `Select` restyled to the 228×32 spec? Should the
  placeholder change to "Project"?
- **Q3 — User menu.** What goes in it besides **Log out** (for example the
  username or a settings entry)? Should the whole user block open it, or only
  the chevron? This needs a shadcn `dropdown-menu` primitive, which isn't
  installed yet.
- **Q4 — Bee logo.** Does this design adopt the bee as the app mark, replacing
  the sprout? If so, should the favicon change too? Which asset: the Figma
  "ShadcnDesign Logo" frame, or a bee from the Honey Bee Branding canvas?
- **Q5 — Neutral vs. zinc.** Should the app's theme move to shadcn neutral to
  match `#0a0a0a`, or keep zinc and treat the difference as immaterial?
- **Q6 — Logo click.** Should the logo link anywhere, for example to the most
  recent note?
- **Q7 — Narrow widths.** The design shows 1280px only. What should happen
  below ~900px: collapse the button labels to icons, or move items into the
  user menu?

### 1.6 Implementation constraints

The task breakdown lives in beads. These constraints apply whichever way the
work is split:

- The project fallback effect in `Sidebar.tsx` (pick the first project when the
  remembered one is gone) must move with the picker. If it doesn't, a fresh
  login shows no project.
- `SWITCHER_SHORTCUT` moves from `Sidebar.tsx` to wherever Find Note is
  rendered.
- The nav bar needs the shadcn `dropdown-menu` primitive, which isn't installed,
  and a button `xs` size if `button.tsx` doesn't have one.

### 1.7 Done when

- Every NB requirement is met.
- These work in the browser: switching projects, opening a note in another
  project, Find Note and Ctrl/Cmd+O, New Note, Manage Projects, Log out, and
  dark mode.
- `yarn build` passes.
- The root `CLAUDE.md` describes the nav bar as current behavior.

---

## 2. Side Pane

*To be written: Figma page `Side Pane` (`12:2810`).*
