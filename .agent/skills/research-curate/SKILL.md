---
name: research-curate
description: Orchestrate the auto-research loop: read the experiment DAG summary and insights, update falsifiable insights, dispatch differentiated parallel worker branches in isolated git worktrees, trigger independent read-only verification via `research-verify` (max 1-2 rounds), and present deduplicated Pareto-frontier candidates for human sign-off. Use when running iterative research experiments or reviewing experiment progress.
---

# Research Curate

Main orchestrator for iterative auto-research. Runs directly in the execution environment (e.g. IDC CLI) without creating per-experiment handoff tickets; only use `task-handoff` as a coarse-grained wrapper when crossing machines/environments.

## Scripts & State Layout

- Summary & Pareto CLI: `~/.agents/skills/research-verify/scripts/stats.py`
- Verification CLI: `~/.agents/skills/research-verify/scripts/verify.py`
- State directory (shared disk, outside git worktree): `../<repo>-research-state/` (or `$RESEARCH_STATE_DIR`):
  - `runs/<exp_id>/` — immutable per-run directory (`meta.json`, `commit.txt`, `diff.patch`, `eval.log`, `samples.jsonl`, `review.json`, `review.md`)
  - `summary.md` — auto-refreshed Markdown table of all runs
  - `insights.md` — falsifiable experimental hypotheses (updated single-threaded by curator only)

## Loop Procedure

### 1. Read Current State

1. Refresh and read the global DAG summary:
   ```bash
   python3 ~/.agents/skills/research-verify/scripts/stats.py summary --repo . --write
   ```
2. Read `../<repo>-research-state/insights.md` and, if present, the latest user-confirmed entries in `docs/decisions.md` (`decision-log`).
3. Confirm budget / scope for this iteration (number of parallel branches, rounds, or focus direction from the user).

### 2. Plan Differentiated Exploration Branches

Avoid crowding all workers into the same local optimum. When launching parallel workers, intentionally diversify both **starting parent** and **historical context slice**:

- **Deep-dive leading**: branch from a top/Pareto `accepted` commit to push a promising mechanism further.
- **Cold-branch fork**: branch from an underexplored or orthogonal parent to escape local optima.
- **Failure-fix**: target a recurring failure mode visible in `stats_failed` / `rejected` runs.

For each branch:
1. Create an isolated worktree from the chosen parent commit (or `refs/research/<parent_exp_id>` / `research-baseline`):
   ```bash
   git worktree add -b exp/<short-name> /tmp/wt-<short-name> <parent_commit>
   ```
2. Write a short **worker brief** (do NOT dump raw logs or full history into the prompt):
   - Worktree path, branch name, parent `exp_id`
   - Sub-task hypothesis / exploration angle and local acceptance target
   - 2~5 specific file paths to read on demand (e.g., `../<repo>-research-state/runs/<id>/diff.patch`, `review.md`, `eval.log`, and relevant `insights.md` lines)
   - Reminder to follow `AGENTS.md` and `karpathy-guidelines`, and return the candidate commit SHA when ready
3. For long-running training/data jobs inside a worker, apply `long-task-monitor`.

### 3. Independent Verification & Bounded Review (Max 1~2 Rounds)

Never trust a worker's self-reported score. For each returned commit SHA:

1. Launch a **clean, read-only subagent** loading `research-verify` with:
   - `repo`, `commit_sha`, `parent_exp_id`, `ref_exp_id` (default `baseline_dev`, or parent/leading `exp_id` when comparing A vs B), and `round=1`.
2. If `mech_status != "mech_pass"`, accept the failure record as-is (failed runs stay in `runs/` as dead-end evidence; do not run diff review).
3. If `mech_status == "mech_pass"` and the reviewer returns `rejected` with concrete `Blocker`s:
   - Decide whether to abandon the branch or give the worker **at most 1 fix attempt**.
   - Any fix produces a **new commit** and must go through a fresh `verify.py run` (new `exp_id`, `parent_exp_id` pointing to the rejected run) and a final `round=2` review.
   - Never exceed 2 review rounds; if still rejected, stop and record/escalate.
4. Once verified (pass or fail), remove the temporary worktree and branch (`git worktree remove` + `git branch -D`). The commit remains permanently reachable via `refs/research/<exp_id>`.

### 4. Update Memory (`insights.md`)

Only the curator writes `insights.md`, single-threaded after each round. Keep entries crisp and falsifiable:

```markdown
### I<n> <Claim in one sentence>
- Evidence: `<exp_id>`, `<exp_id>`
- Scope / Boundary: when this holds and when it does not
- Status: active | falsified by `<exp_id>`
```

- Every insight must point to concrete `exp_id`s.
- When new data overturns an older insight, mark the old entry `falsified by <exp_id>` instead of deleting history.
- Do **not** put user-confirmed project rules or scope changes here — record those in `docs/decisions.md` via `decision-log`.

### 5. Deduplicate & Escalate at Pareto Frontier

1. Compute the current valid dev frontier:
   ```bash
   python3 ~/.agents/skills/research-verify/scripts/stats.py pareto --repo . --split dev
   ```
   Use `stats.py compare --repo . --cand <exp_a> --ref <exp_b>` for offline paired comparison between any two archived candidates without re-running eval.
2. Cluster frontier candidates by underlying approach and deduplicate near-identical tweaks.
3. Pause and present the compact trade-off table (2~3 distinct approaches, metrics + CI, key diffs, open risks) to the user when:
   - The round/branch budget finishes,
   - Improvements plateau at the Pareto frontier, or
   - Trade-offs require human judgment.
4. **Final holdout check & merge (human-triggered only)**:
   - Only after the user picks final candidate(s) and provides the external holdout path, run:
     ```bash
     python3 ~/.agents/skills/research-verify/scripts/verify.py run --repo . --commit <sha> --holdout <external_path>
     ```
   - Before merging the winning branch into `main`, run `deslop` on the diff and record the chosen direction in `docs/decisions.md` via `decision-log`.
