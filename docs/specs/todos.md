Status: in progress · Epic: GNO-28 · PR: https://github.com/jeff-tassin/gnosis/pull/11 · Figma: none

# Todos

Planned behavior, not current behavior. Terms in bold are defined in
[`GLOSSARY.md`](../../GLOSSARY.md).

A user writes **todo items** in their notes as lines starting with `#todo`. The
server keeps a table of them, refreshed on every note save. A per-project
**todo manager** page lists them, lets the user put them in a **manual order**,
and lets the user complete them. A **completed todo** is removed from its note
and kept in the **todo archive**.

Because completing a todo makes the server edit a note's text, the feature also
adds a version conflict check to every note save.

## Requirements

### Save conflict check (V)

Built first; completing a todo depends on it.

- **V1** Every note save states the version of the note it was based on.
- **V2** The server rejects a save whose base version is not the note's current
  version, and leaves the note unchanged. This applies to every save, not only
  saves that follow a todo completion.
- **V3** When a save is rejected, the client stops autosaving that note and
  shows the user two choices:
  - **Keep mine:** the browser's text overwrites the server's note.
  - **Reload:** the browser's unsaved edits are discarded and the server's note
    is loaded.
- **V4** Autosave resumes after the user has chosen.

### Todo item syntax (T)

- **T1** A line defines a todo item when its first text is `#todo`, followed by
  at least one space, followed by a title. Leading spaces before `#todo` are
  ignored.
- **T2** The tag is case-sensitive: `#TODO` and `#Todo` define no item.
- **T3** Only the exact tag counts: `#todo/urgent` defines no item.
- **T4** `#todo` anywhere else on a line defines no item (`- #todo buy milk`,
  `## #todo plan`, `buy milk #todo`).
- **T5** A `#todo` with no title after it defines no item.
- **T6** A `#todo` line inside code (a fenced block or an inline code span)
  defines no item, as for all tags.
- **T7** The **todo title** is the rest of the line after `#todo`, trimmed.
  Other tags, wikilinks and inline markdown stay in it as written.
- **T8** `#todo` remains an ordinary tag: it is stored, listed and filterable
  like any other tag, and a note renders it as a tag, with no checkbox.

### Todo item storage (S)

- **S1** Todo items are stored in a `gnosis.todo_items` table. Each item has its
  own id, its owner, its note, its project, its title, its line number in the
  note and its manual order position.
- **S2** On every note save (create and update) the server parses the note text
  and brings the note's items up to date in the same transaction.
- **S3** Items are matched by title within the note. Items with the same title
  are matched in order of appearance.
- **S4** A matched item keeps its id, its creation date and its manual order
  position; its line number is refreshed.
- **S5** A line with no matching item creates a new item, placed at the end of
  the project's manual order. A changed title is therefore a new item.
- **S6** An item with no matching line is deleted. It is not archived.
- **S7** Two items in one note may have the same title.
- **S8** Deleting a note deletes its todo items. They are not archived.
- **S9** Moving a note to another project moves its todo items to that project,
  at the end of its manual order.
- **S10** `#todo` lines in notes written before this feature are not scanned.
  They become items when their note is next saved.
- **S11** Todo items follow the ownership rules of all user data: scoped by
  `user_id`, and another user's items answer 404.

### Todo manager (M)

- **M1** The TODO button in the nav bar opens the todo manager. Today it is a
  disabled placeholder.
- **M2** The manager is a page with its own address, shown in the main area in
  place of a note.
- **M3** It lists every todo item of the project selected in the nav bar's
  project picker. Changing the picker changes the list.
- **M4** Each row shows a checkbox, the todo title, the name of the source note,
  and a view icon.
- **M5** The title is rendered as markdown. A wikilink in it opens that note
  (creating it, in the todo's project, if it does not exist). A tag in it
  filters by that tag.
- **M6** The view icon opens a read-only dialog showing the rendered title, the
  source note's name as a link that opens the note, and a button that completes
  the todo. Clicking elsewhere on the row does nothing.
- **M7** The manager offers three sorts:
  - **Manual:** the project's stored manual order. This is the default.
  - **Title:** A to Z, ignoring letter case.
  - **Date created:** newest first.
- **M8** The chosen sort is remembered in the browser.
- **M9** Rows can be dragged only in the manual sort. Dropping a row stores the
  new manual order. Order positions need not be consecutive.
- **M10** There is one manual order per project, the same on every device.
  Sorting by title or date does not change it.
- **M11** The manager cannot create, rename or delete todo items. That is done
  by editing the note.
- **M12** When the project has no todo items, the page says so and explains
  that a line starting with `#todo` creates one.

### Completing and the archive (C)

- **C1** Checking a row's checkbox, or pressing the dialog's button, completes
  the todo.
- **C2** Completing removes the item's whole line from the note's text, deletes
  the item, and writes an entry to the `gnosis.todo_item_archive` table, in one
  transaction. The note gets a new version (see V).
- **C3** For duplicate titles, only the completed item's own line is removed.
- **C4** An archive entry holds the todo's title, a body (empty until bodies
  exist), the project, the source note, that note's title at the time, and when
  it was completed.
- **C5** An archive entry survives the deletion of its source note, keeping the
  note's title as text.
- **C6** Archive entries are deleted with their project. They never block
  deleting a project.
- **C7** The archive has no interface: no page lists it and a completed todo
  cannot be restored.
- **C8** If a browser tab still holds the note's text from before the
  completion, its next save is rejected (V2). If the user keeps their text, the
  `#todo` line is back in the note and becomes a new todo item (S5); the archive
  entry stays.

## Out of scope

- A todo body and the `#end` tag that closes it. The parser reads titles only.
- Named lists of todo items.
- Viewing or restoring archived todos.
- Completing a todo from inside a note.
- Scanning existing notes for `#todo` lines.

## Visual spec

No Figma file yet. The manager uses the existing shadcn primitives and the
app's current look:

- A page heading with the project's name and a sort control (manual, title,
  date created).
- A list of rows. Left to right: drag handle (manual sort only), checkbox,
  rendered title, source note name in muted text, view icon.
- The dialog uses the existing dialog primitive.

## Decisions

- **Items are identified by note plus title, not by line number.** A line
  number changes whenever text is added above the item, which would discard the
  item's manual order. The line number is stored and refreshed instead.
- **The date sort uses `created_at`, not `updated_at`.** A title never changes,
  so the only updates to an item are a shifted line number and a changed manual
  order, neither of which the user thinks of as modifying the todo.
- **Every save is version-checked, not only saves after a completion.** The
  same note open in two tabs already overwrites itself silently; the check
  fixes both cases with one rule.
- **A note's version is an integer column**, `gnosis.notes.version`,
  incremented on every save. `updated_at` was not used: its trigger fires only
  when the title, text or project change, and timestamps compare awkwardly
  across JSON.
- **Tables follow the standard design** in `gnosis-server/CLAUDE.md`:
  auto-incrementing `id`, `created_at`, `updated_at` with its trigger, in the
  `gnosis` schema.
- **Manual order positions are fractional** (`gnosis.todo_items.position`,
  FLOAT8). A dragged item gets a position between its new neighbors', so a drag
  rewrites one row. Only when no number is left between two neighbors must the
  project's positions be renumbered.
