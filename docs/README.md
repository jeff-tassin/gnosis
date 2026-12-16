# Docs

Documentation in this repo comes in three kinds, kept apart so that a plan is
never mistaken for a description of the app.

| Kind | Where | Describes | Lifetime |
|---|---|---|---|
| **Current docs** | `CLAUDE.md`, `gnosis-client/CLAUDE.md`, `gnosis-server/CLAUDE.md`, `docs/design/` | The app as it is on `main` | Permanent. Updated in the same PR as the code they describe |
| **Decisions** (ADRs) | `docs/adr/` | Why something is the way it is | Permanent. Not updated; a later ADR replaces an earlier one |
| **Specs** | `docs/specs/` | Planned behavior that is not built yet | Temporary. Deleted when their epic ships |

Work itself (tasks, decisions, progress) is tracked in Linear, not in any
of these.

## Specs

- One file per epic, named after it: `docs/specs/<epic>.md`. An epic is a
  Linear issue whose sub-issues are its features and tasks.
- Each starts with a status line:

  ```markdown
  Status: draft | approved | in progress · Epic: GNO-<n> · PR: <link> · Figma: <link>
  ```

- A spec holds requirements, a visual spec and decisions. It holds no to-do
  list, because the epic's sub-issues are the to-do list.
- Each open question is an issue under the epic. When one is answered, the
  question in the spec is replaced with the decision and its reason.

## Lifecycle

1. **Propose:** write the spec (`draft`) and open a PR. Create the epic and its
   features in Linear.
2. **Decide:** answer the open questions and record each answer in the spec.
   Then mark it `approved`.
3. **Plan:** create the task issues under the epic's features, and add their
   dependencies. Each task's description ends with a `Spec:` line naming the
   requirements it covers (`Spec: docs/specs/<epic>.md: V1, V3-V5`); the epic
   and its features name the path alone. `scripts/spec-status` then shows the
   status of every requirement.
4. **Build:** mark the spec `in progress`. Each task's PR also updates the
   current docs for the behavior it ships.
5. **Finish:** the last task's PR deletes the spec. Any lasting visual reference
   moves to `docs/design/`. Close the epic.

A spec that has stayed in `draft` for weeks should be finished, or its epic
canceled, rather than left in the repo.
