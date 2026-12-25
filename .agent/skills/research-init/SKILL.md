---
name: research-init
description: Align task regime, North-Star target, and human acceptance criteria, survey external SOTA and mainstream paradigms, and lock the baseline before starting an auto-research loop. Produces `.research/spec.json`, `.research/state/landscape.md`, `.research/rubrics.md` via `research-taste`, initializes the project `decisions.md` via `decision-log`, appends concise worker and decision-logging rules to `AGENTS.md`, pins the `research-baseline` git tag, and runs the initial baseline verification. Use when starting auto-research on a new task or formally revising evaluation contracts/targets with explicit user sign-off.
---

# Research Init

One-time interactive alignment before any autonomous experiment runs. Never guess thresholds or invent evaluation metrics without user confirmation.

## Scripts & Assets

- Template worker rules: [assets/AGENTS.research.md](assets/AGENTS.research.md)
- Example spec: [assets/spec.example.json](assets/spec.example.json)
- Verification CLI: `~/.agents/skills/research-verify/scripts/verify.py`

## Workflow

### 1. Task Regime, External Landscape & Paradigm Survey (Before Locking Contracts)

Before finalizing evaluation contracts or opening Round 1 directions, classify the task regime and perform a focused external survey (web search, competition leaderboards/discussions, papers, strong open-source baselines, plus any user-provided references) so the team does not design contracts around the wrong task paradigm or a low-ceiling starter baseline:

1. **Task regime classification** (never default every project to ML generalization rules):
   - **Regime A — Generalization / Unseen-Test** (e.g., ML training, LLM/agent benchmarks): true objective is unseen-distribution generalization. Enforce strict dev-overfitting guardrails, ban cross-run solution reuse/caching, and isolate score-only blind holdout sets.
   - **Regime B — Fixed-Instance Optimization / Search** (e.g., combinatorial optimization, compiler/scheduling tuning, public-puzzle competitions where all target instances are known and deterministically verified): true objective is pushing the final verified score as far as possible. Do **not** impose inapplicable ML generalization bans that block legitimate high-ceiling workflows (such as warm-start continuation, multi-solution pool recombination, or long-horizon per-instance compute); keep anti-cheating focused on exact rule verification and forbidding hardcoded lookup answers. When helpful, pair a fast algorithm-comparison contract with an offline long-horizon refinement pipeline.
2. **External SOTA & reference tiers**: identify the current top/SOTA score (or leaderboard tiers / strongest published baselines) and any known theoretical bounds.
3. **Mainstream high-ceiling paradigms (2–4 distinct families)**: map the distinct algorithmic or modeling paradigms that actually reach top performance — not just the easiest starter baseline — including what execution mode or compute budget each paradigm relies on (e.g., single-pass online inference vs. offline long-horizon optimization / warm-start refinement, two-stage pipelines, exact solvers, hardware requirements).
4. **Known dead ends & common traps**: note approaches already shown to hit an early ceiling or suffer diminishing returns.
5. **Hardware & contract reality check**: inspect actual available hardware on the execution host (CPU cores, GPUs, memory, disk) before sizing `timeout_sec` or compute assumptions, and verify whether the planned `eval_cmd`, `timeout_sec`, or input/state rules would accidentally block a high-ceiling paradigm. Surface any mismatch to the user during Step 2 before locking `.research/spec.json`.

Summarize this concisely for the user, and persist it to `.research/state/landscape.md` (gitignored live state, refreshed continuously during `research-curate` alongside new directions and experimental feedback).

### 2. Align Acceptance Criteria & North-Star Target (Human-in-the-Loop)

Clarify and confirm these 6 items with the user, grounded in the Step 1 external landscape (skip any already settled in `doc/decisions.md`, `docs/decisions.md`, or `protocols/<task>.md`):

1. **Task regime & North-Star target**:
   - Confirm whether the project is **Regime A (Generalization)** or **Regime B (Fixed-Instance Optimization)**, and pin the concrete **North-Star Target** (e.g., external SOTA/leaderboard tier or business metric goal) plus the hardware budget. Record both in `.research/rubrics.md` and `.research/state/landscape.md` so every later topic can evaluate expected gain against the remaining gap to target.
2. **Evaluation mode**:
   - `objective`: 1 `primary` metric + 0..K `guardrail` metrics + 0..N `hard_gates` (gated by paired bootstrap 95% CI lower bound).
   - `pareto`: 0..N `hard_gates` / `guardrail` + **2~3 `objective` metrics** (no arbitrary weighted sum; final trade-off decided by user at Pareto frontier).
3. **Eval command, test-set sufficiency & output contract**:
   - For Regime A, confirm `dev` / `holdout` coverage is representative of the real unseen distribution (noting any structurally hidden private-test gap in `.research/rubrics.md`). For Regime B, confirm exact deterministic verification and explicitly state whether warm-start continuation or cross-run solution pooling is allowed.
   - Confirm `eval_cmd` (e.g., `.venv/bin/python eval/run_eval.py`) and `timeout_sec` (calibrated against actual host hardware).
   - `verify.py` injects `RESEARCH_SPLIT` (`dev` | `holdout`), `RESEARCH_DATA_DIR` (external holdout path or empty), and `RESEARCH_EVAL_OUT` (output directory).
   - `eval_cmd` must write `$RESEARCH_EVAL_OUT/summary.json`:
     `{"gates": {"<gate>": true}, "metrics": {"<summary_metric>": 0.0}}`
   - For any metric with `"source": "samples"`, `eval_cmd` must also write `$RESEARCH_EVAL_OUT/samples.jsonl` (one JSON per line: `{"id": "<sample_id>", "metrics": {"<metric>": 0.0}}`). Point estimate and paired bootstrap CI are computed exclusively from `samples.jsonl` (single source of truth).
4. **Protected paths**:
   - Confirm files and directories workers must never edit, starting from `protected_paths` in [assets/spec.example.json](assets/spec.example.json) plus any project shared-library directories.
5. **Test / holdout isolation (score-only, Regime A)**:
   - Keep locked test, holdout, and OOD sets outside the task git repo. Pass them manually via `--holdout <external_path>` only at final selection.
   - Confirm which splits are diagnostic (`dev`) and which are score-only (`test`/`holdout`). Score-only splits output aggregate metrics, paired CI, and gate verdicts only, so confirm `eval_cmd` prints no per-sample test details to stdout. (For Regime B with no hidden split, record `none` explicitly in `.research/rubrics.md`.)
6. **Qualitative Research Rubrics, Autonomy Boundary & Briefing Sink (`.research/rubrics.md` + `.research/precedents.md`)**:
   - Load `research-taste` to elicit and confirm the initial `.research/rubrics.md` (task regime & North-Star target, simplicity vs gain bar, acceptable vs forbidden patterns, task-specific preferences, Tier-1/2/3 autonomy boundary, optional external holdout path, and optional executive briefing page such as an iWiki doc) and initialize `.research/precedents.md` for evolving user taste precedents.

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

### 5. Mid-Project Contract / Target Revision (Explicit User Sign-Off Only)

Use this procedure **only** after the user explicitly approves revising the North-Star target or evaluation contract (e.g., changing `timeout_sec`, switching from cold-start to warm-start, or modifying `eval/`):

1. Record the contract/target revision and rationale as a new `D<n>` entry in `decisions.md`.
2. Preserve prior traceability without weakening `verify.py` tamper checks: tag the previous baseline (`git tag research-baseline-v<k> research-baseline`) and move `.research/state/runs/` (and `holdout_private/`, if present) into `.research/state/archive/v<k>/` while keeping `landscape.md`, `insights.md`, `experiments.md`, and `topics.md` intact as continuous memory.
3. Commit the user-approved contract updates on `main`, move the baseline tag (`git tag -f research-baseline`), and run `verify.py run --repo . --baseline` to establish the clean v<k+1> baseline.

## Done Criteria

Report to the user: task regime, North-Star target, verified host hardware, external SOTA & candidate paradigms recorded in `.research/state/landscape.md`, pinned `research-baseline` commit, baseline dev metrics, state directory path, and confirmation that `research-curate` is ready to run.
