# Docs

Documentation in this repo comes in two kinds, kept apart so that a plan is
never mistaken for a description of the app.

| Kind | Where | Describes | Lifetime |
|---|---|---|---|
| **Current docs** | `CLAUDE.md`, `gnosis-client/CLAUDE.md`, `gnosis-server/CLAUDE.md`, `docs/design/` | The app as it is on `main` | Permanent. Updated in the same PR as the code they describe |
| **Specs** | `docs/specs/` | Planned behavior that is not built yet | Temporary. Deleted when their epic ships |

Work itself (tasks, decisions, progress) is tracked in beads (`bd`), not in
either kind of doc.

## Specs

- One file per beads epic, named after it: `docs/specs/<epic>.md`.
- Each starts with a status line:

  ```markdown
  Status: draft | approved | in progress · Epic: <bead id> · PR: <link> · Figma: <link>
  ```

- A spec holds requirements, a visual spec and decisions. It holds no to-do
  list, because the task beads are the to-do list.
- Each open question is a `decision` bead. When one is answered, the question in
  the spec is replaced with the decision and its reason.

## Lifecycle

1. **Propose:** write the spec (`draft`) and open a PR. Create the epic and its
   features in beads.
2. **Decide:** answer the `decision` beads and record each answer in the spec.
   Then mark it `approved`.
3. **Plan:** create task beads that cite the spec's requirement IDs, and add
   their dependencies.
4. **Build:** mark the spec `in progress`. Each task's PR also updates the
   current docs for the behavior it ships.
5. **Finish:** the last task's PR deletes the spec. Any lasting visual reference
   moves to `docs/design/`. Close the epic (`bd epic close-eligible`).

A spec that has stayed in `draft` for weeks should be finished, or its epic
deferred (`bd defer`), rather than left in the repo.
