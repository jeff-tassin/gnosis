# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Build & Development Commands

```bash
yarn dev                    # Start dev server on port 4003 with Vite HMR
yarn build                  # Build for production (vite build + tsc type-check)
yarn preview                # Preview production build locally
yarn test                   # Run all tests with Vitest
yarn test path/to/file      # Run a single test file
```

### Adding UI Components

```bash
pnpm dlx shadcn@latest add <component>   # Add a shadcn component (e.g., button, card)
```

## Architecture Overview

This is the web client for Gnosis — a React 19 + TypeScript frontend built
with TanStack ecosystem tools that talks to the FastAPI `gnosis-server`. See
`../CLAUDE.md` for the product rules.

### Tech Stack
- **Bundler**: Vite with auto code splitting for routes
- **Routing**: TanStack Router (file-based routing)
- **Server State**: TanStack Query for API data and caching
- **Styling**: Tailwind CSS v4 (+ `@tailwindcss/typography` for rendered notes)
- **UI Components**: Shadcn UI (prefer Shadcn components when possible)
- **Markdown**: react-markdown (CommonMark) + rehype-highlight (highlight.js)
- **Testing**: Vitest

### Source Structure
- `src/routes/` - File-based routing; new `.tsx` files automatically become routes
- `src/routes/__root.tsx` - Root layout: shows the login page or the app shell
- `src/components/layout/` - `AppShell` (nav bar on top; sidebar + viewer below;
  quick switcher), `NavBar` and `Sidebar`
- `src/components/note/` - Note viewer (`NoteView`: edit/live modes, autosave),
  `NoteEditor`, `NoteMarkdown`, `QuickSwitcher`, `NoteList`, dialogs
- `src/components/project/`, `src/components/tag/`, `src/components/auth/`
- `src/hooks/` - TanStack Query hooks; one file per resource (e.g. `useNotes.ts`)
  wrapping the fetch calls and mutations for that resource
- `src/lib/api.ts` - `apiFetch`, the one wrapper around `fetch` for `/api/*`
- `src/lib/uiState.ts` - Client-only view state (selected project, sort,
  view mode, tag filter, quick switcher open), persisted to localStorage
- `src/integrations/tanstack-query/` - QueryClient setup
- `src/routeTree.gen.ts` - Auto-generated route tree (do not edit manually)

### Key Patterns
- Root context pattern: `__root.tsx` provides `MyRouterContext` with shared QueryClient
- Data access lives in per-resource hooks under `src/hooks/`. Each hook module
  defines the resource's TypeScript types (mirrors of `api_schemas.py`),
  request functions, and exported `useX` query/mutation hooks. Mutations
  invalidate the relevant query keys in `onSuccess`.
- One `['notes', 'list']` query (summaries of all the user's notes) feeds the
  sidebar, the quick switcher, and wikilink resolution; filtering and sorting
  are pure functions in `components/note/noteFilters.ts`.
- `[[wikilinks]]` and `#tags` are turned into links by the remark plugin in
  `components/note/remarkGnosisLinks.ts`, which works on the parsed markdown
  tree so code is left alone. Its tag pattern mirrors the server's
  `NoteService._TAG_PATTERN` — change both together.
- Logic worth testing goes in a plain `.ts` module with a colocated
  `.test.ts(x)` file.
- File names must differ by more than case (macOS is case-insensitive):
  `NoteList.tsx` and `noteList.ts` would collide.

### TypeScript
- Strict mode enabled with no unused locals/parameters
- Path alias: `@/*` maps to `./src/*`
- Target: ES2022

## Server API Integration

The client connects to the FastAPI `gnosis-server` at `http://localhost:7078`.
The server mounts all routes under an `/api` prefix. Vite proxies `/api/*`
requests to the server (stripping the `/api` prefix before forwarding).

### API Reference

See `../gnosis-server/src/routes/` for full endpoint implementations and
`../gnosis-server/src/routes/api_schemas.py` for the request/response schemas.
