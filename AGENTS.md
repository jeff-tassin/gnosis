# Agent Instructions

## Non-Interactive Shell Commands

**ALWAYS use non-interactive flags** with file operations to avoid hanging on confirmation prompts.

Shell commands like `cp`, `mv`, and `rm` may be aliased to include `-i` (interactive) mode on some systems, causing the agent to hang indefinitely waiting for y/n input.

**Use these forms instead:**
```bash
# Force overwrite without prompting
cp -f source dest           # NOT: cp source dest
mv -f source dest           # NOT: mv source dest
rm -f file                  # NOT: rm file

# For recursive operations
rm -rf directory            # NOT: rm -r directory
cp -rf source dest          # NOT: cp -r source dest
```

**Other commands that may prompt:**
- `scp` - use `-o BatchMode=yes` for non-interactive
- `ssh` - use `-o BatchMode=yes` to fail instead of prompting
- `apt-get` - use `-y` flag
- `brew` - use `HOMEBREW_NO_AUTO_UPDATE=1` env var

## Issue Tracking

Work is tracked in **Linear** (issues are `GNO-<n>`). Beads (`bd`) is no longer used; older commits and branches carry its ids (`gnosis-<id>`).

- Refer to work by its Linear identifier in branch names, commits, and PRs.
- An issue for work described in `docs/specs/` ends its description with a `Spec:` line. A task (an issue with no sub-issues) names the spec and the requirements it covers: `Spec: docs/specs/todos.md: V1, V3-V5`. An epic or feature names the path alone: `Spec: docs/specs/todos.md`. Do not repeat the reference elsewhere in the description.
- `scripts/spec-status [spec]` shows every requirement of a spec with its status and the issues that cover it. It needs `LINEAR_API_KEY`.
- Do not commit or push unless the user asks. At handoff, report the changed files, what was validated, and the suggested next commands.
