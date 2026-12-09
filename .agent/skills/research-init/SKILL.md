---
name: research-init
description: Align human acceptance criteria and lock the baseline before starting an auto-research loop. Produces `.research/spec.json`, appends concise worker rules to `AGENTS.md`, pins the `research-baseline` git tag, and runs the initial baseline verification. Use when starting auto-research on a new task or recalibrating evaluation criteria before experiments run.
---

# Research Init

One-time interactive alignment before any autonomous experiment runs. Never guess thresholds or invent evaluation metrics without user confirmation.

## Scripts & Assets

- Template worker rules: [assets/AGENTS.research.md](assets/AGENTS.research.md)
- Example spec: [assets/spec.example.json](assets/spec.example.json)
- Verification CLI: `~/.agents/skills/research-verify/scripts/verify.py`

## Workflow

### 1. Align Acceptance Criteria (Human-in-the-Loop)

Clarify and confirm these 4 items with the user (skip any already settled in `docs/decisions.md` or `protocols/<task>.md`):

1. **Evaluation mode**:
   - `objective`: 1 `primary` metric + 0..K `guardrail` metrics + 0..N `hard_gates` (gated by paired bootstrap 95% CI lower bound).
   - `pareto`: 0..N `hard_gates` / `guardrail` + **2~3 `objective` metrics** (no arbitrary weighted sum; final trade-off decided by user at Pareto frontier).
2. **Eval command & output contract**:
   - Confirm `eval_cmd` (e.g., `.venv/bin/python eval/run_eval.py`) and `timeout_sec`.
   - `verify.py` injects `RESEARCH_SPLIT` (`dev` | `holdout`), `RESEARCH_DATA_DIR` (external holdout path or empty), and `RESEARCH_EVAL_OUT` (output directory).
   - `eval_cmd` must write `$RESEARCH_EVAL_OUT/summary.json`:
     `{"gates": {"<gate>": true}, "metrics": {"<summary_metric>": 0.0}}`
   - For any metric with `"source": "samples"`, `eval_cmd` must also write `$RESEARCH_EVAL_OUT/samples.jsonl` (one JSON per line: `{"id": "<sample_id>", "metrics": {"<metric>": 0.0}}`). Point estimate and paired bootstrap CI are computed exclusively from `samples.jsonl` (single source of truth).
3. **Protected paths**:
   - Confirm directories workers must never edit (default: `AGENTS.md`, `.research/spec.json`, `eval/**`, plus any shared library dirs).
4. **Holdout policy**:
   - If a locked holdout set exists, keep it **outside** the task git repo. Never store holdout data inside the repo; it is passed manually via `--holdout <external_path>` only at final selection.

### 2. Write Repo Contract Files

1. Write `.research/spec.json` based on [assets/spec.example.json](assets/spec.example.json).
2. Append [assets/AGENTS.research.md](assets/AGENTS.research.md) into the repo's `AGENTS.md` (preserve all existing content, such as `init-repo` `.venv` rules).
3. Optional local git hook (only if user wants pre-commit blocking in addition to `verify.py run`):
   `python3 ~/.agents/skills/research-verify/scripts/verify.py check-diff --repo . --staged`

### 3. Lock Baseline & Run Initial Verification

1. Show `.research/spec.json` and the `AGENTS.md` diff to the user for explicit confirmation.
2. Commit the contract files on `main` (or the agreed base branch) and pin the immutable baseline tag:
   ```bash
   git add .research/spec.json AGENTS.md
   git commit -m "chore: init auto-research spec and worker rules"
   git tag research-baseline
   ```
3. Run baseline verification (creates lock-free state under `../<repo>-research-state/` by default, overridable via `RESEARCH_STATE_DIR` or `--state-dir`):
   ```bash
   python3 ~/.agents/skills/research-verify/scripts/verify.py run --repo . --baseline
   ```
   If the baseline run fails due to a spec/eval setup error before any candidate experiment exists, fix with user confirmation, move the tag (`git tag -f research-baseline`), and re-run `--baseline`.
4. Initialize `../<repo>-research-state/insights.md` with a short header if it does not exist.
5. If the project maintains `docs/decisions.md`, record adopting `.research/spec.json` via `decision-log`.

## Done Criteria

Report to the user: pinned `research-baseline` commit, baseline dev metrics, state directory path, and confirmation that `research-curate` is ready to run.
