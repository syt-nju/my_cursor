---
description: Implement the next task incrementally — build, test, verify, commit
---

# Build

Load and follow the `incremental-implementation` skill (`.agent/skills/incremental-implementation/SKILL.md`) and the mandatory `karpathy-guidelines` skill (`.agent/skills/karpathy-guidelines/SKILL.md`).

Pick the next pending task from the plan. For each task:

1. Read the task's acceptance criteria
2. Load relevant context (existing code, patterns, types)
3. Implement the smallest coherent slice
4. Add or update focused tests for the expected behavior
5. Run the full test suite to check for regressions
6. Run the build to verify compilation
7. Commit with a descriptive message
8. Mark the task complete and move to the next one

If any step fails, stop, identify the smallest root cause, fix it within the task scope, and rerun the failed verification before continuing.
