---
name: research-init
description: Align human acceptance criteria, survey external SOTA and mainstream paradigms, and lock the baseline before starting an auto-research loop. Produces `.research/spec.json`, `.research/state/landscape.md`, `.research/rubrics.md` via `research-taste`, initializes the project `decisions.md` via `decision-log`, appends concise worker and decision-logging rules to `AGENTS.md`, pins the `research-baseline` git tag, and runs the initial baseline verification. Use when starting auto-research on a new task or recalibrating evaluation criteria before experiments run.
---

# Research Init

One-time interactive alignment before any autonomous experiment runs. Never guess thresholds or invent evaluation metrics without user confirmation.

## Scripts & Assets

- Template worker rules: [assets/AGENTS.research.md](assets/AGENTS.research.md)
- Example spec: [assets/spec.example.json](assets/spec.example.json)
- Verification CLI: `~/.agents/skills/research-verify/scripts/verify.py`

## Workflow

### 1. External Landscape & Paradigm Survey (Before Locking Contracts)

Before finalizing evaluation contracts or opening Round 1 directions, perform a focused external survey (web search, competition leaderboards/discussions, papers, strong open-source baselines, plus any user-provided references) so the team does not design contracts around a low-ceiling starter paradigm:

1. **External SOTA & reference tiers**: identify the current top/SOTA score (or leaderboard tiers / strongest published baselines) and any known theoretical bounds.
2. **Mainstream high-ceiling paradigms (2–4 distinct families)**: map the distinct algorithmic or modeling paradigms that actually reach top performance — not just the easiest starter baseline — including what execution mode or compute budget each paradigm relies on (e.g., single-pass online inference vs. offline long-horizon optimization / warm-start refinement, two-stage pipelines, exact solvers, hardware requirements).
3. **Known dead ends & common traps**: note approaches already shown to hit an early ceiling or suffer diminishing returns.
4. **Contract implications**: check whether the planned `eval_cmd`, `timeout_sec`, input/state rules, or hardware assumptions would accidentally block a high-ceiling paradigm. Surface any mismatch to the user during Step 2 before locking `.research/spec.json`.

Summarize this concisely for the user, and persist it to `.research/state/landscape.md` (gitignored live state, refreshed during `research-curate` whenever the frontier moves or mainline plateaus).

### 2. Align Acceptance Criteria (Human-in-the-Loop)

Clarify and confirm these 5 items with the user, grounded in the Step 1 external landscape (skip any already settled in `doc/decisions.md`, `docs/decisions.md`, or `protocols/<task>.md`):

1. **Evaluation mode**:
   - `objective`: 1 `primary` metric + 0..K `guardrail` metrics + 0..N `hard_gates` (gated by paired bootstrap 95% CI lower bound).
   - `pareto`: 0..N `hard_gates` / `guardrail` + **2~3 `objective` metrics** (no arbitrary weighted sum; final trade-off decided by user at Pareto frontier).
2. **Eval command, test-set sufficiency & output contract**:
   - Confirm the `dev` / `holdout` test coverage first: make sure the evaluation suite is sufficiently representative of the real unseen distribution (enough scenarios, genres, seeds, or OOD slices so generalization is measured empirically rather than guessed). If parts of the real test distribution are structurally hidden (e.g., competition private test), explicitly note that gap for `.research/rubrics.md`.
   - Confirm `eval_cmd` (e.g., `.venv/bin/python eval/run_eval.py`) and `timeout_sec`.
   - `verify.py` injects `RESEARCH_SPLIT` (`dev` | `holdout`), `RESEARCH_DATA_DIR` (external holdout path or empty), and `RESEARCH_EVAL_OUT` (output directory).
   - `eval_cmd` must write `$RESEARCH_EVAL_OUT/summary.json`:
     `{"gates": {"<gate>": true}, "metrics": {"<summary_metric>": 0.0}}`
   - For any metric with `"source": "samples"`, `eval_cmd` must also write `$RESEARCH_EVAL_OUT/samples.jsonl` (one JSON per line: `{"id": "<sample_id>", "metrics": {"<metric>": 0.0}}`). Point estimate and paired bootstrap CI are computed exclusively from `samples.jsonl` (single source of truth).
3. **Protected paths**:
   - Confirm files and directories workers must never edit, starting from `protected_paths` in [assets/spec.example.json](assets/spec.example.json) plus any project shared-library directories.
4. **Test / holdout isolation (score-only)**:
   - Keep locked test, holdout, and OOD sets outside the task git repo. Pass them manually via `--holdout <external_path>` only at final selection.
   - Confirm which splits are diagnostic (`dev`) and which are score-only (`test`/`holdout`). Score-only splits output aggregate metrics, paired CI, and gate verdicts only, so confirm `eval_cmd` prints no per-sample test details to stdout.
5. **Qualitative Research Rubrics, Autonomy Boundary & Briefing Sink (`.research/rubrics.md` + `.research/precedents.md`)**:
   - Load `research-taste` to elicit and confirm the initial `.research/rubrics.md` (simplicity vs gain bar, acceptable vs forbidden patterns, task-specific preferences, Tier-1/2/3 autonomy boundary, optional external holdout path, and optional executive briefing page such as an iWiki doc) and initialize `.research/precedents.md` for evolving user taste precedents.

### 3. Write Repo Contract Files

1. Write `.research/spec.json` based on [assets/spec.example.json](assets/spec.example.json) and ensure `.research/state/` is listed in `.gitignore`.
2. Write the user-confirmed `.research/rubrics.md` and starter `.research/precedents.md` via `research-taste`.
3. Append [assets/AGENTS.research.md](assets/AGENTS.research.md) into the repo's `AGENTS.md` (preserve all existing content, such as `init-repo` `.venv` rules).
4. Initialize the project decision log via `decision-log` (reuse an existing `doc/decisions.md` or `docs/decisions.md`; otherwise create `doc/decisions.md` if `doc/` exists, else `docs/decisions.md`) and record adopting `.research/spec.json` and `.research/rubrics.md` as the next `D<n>` entry, then verify it with `check_log.py`.
5. Optional local git hook (only if user wants pre-commit blocking in addition to `verify.py run`):
   `python3 ~/.agents/skills/research-verify/scripts/verify.py check-diff --repo . --staged`

### 4. Lock Baseline & Run Initial Verification

1. Present the final contract diff (`.research/spec.json`, `.research/rubrics.md`, `AGENTS.md`, and the initial `decisions.md` entry) for user sign-off before committing.
2. Commit the contract files on `main` (or the agreed base branch) and pin the immutable baseline tag:
   ```bash
   git add .research/spec.json .research/rubrics.md AGENTS.md <decisions_md_path>
   git commit -m "chore: init auto-research spec, rubrics, worker rules, and decision log"
   git tag research-baseline
   ```
3. Run baseline verification (creates lock-free, gitignored state under `.research/state/` in the main repo by default, overridable via `RESEARCH_STATE_DIR` or `--state-dir`):
   ```bash
   python3 ~/.agents/skills/research-verify/scripts/verify.py run --repo . --baseline
   ```
   If the baseline run fails due to a spec/eval setup error before any candidate experiment exists, fix with user confirmation, move the tag (`git tag -f research-baseline`), and re-run `--baseline`.
4. Initialize `.research/state/insights.md` with a short header if it does not exist, and write the Step 1 external benchmark/paradigm summary to `.research/state/landscape.md` (with survey date, external SOTA tiers, 2–4 distinct candidate paradigms, and known dead ends).

## Done Criteria

Report to the user: external SOTA & candidate paradigms recorded in `.research/state/landscape.md`, pinned `research-baseline` commit, baseline dev metrics, state directory path, and confirmation that `research-curate` is ready to run.
