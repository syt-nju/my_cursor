---
name: research-verify
description: Independently verify a candidate auto-research commit in a clean detached worktree using `verify.py`, then audit the diff from a fresh read-only perspective to catch reward hacking or hard flaws before recording `accepted` or `rejected`. Designed to be loaded by a clean, stateless, read-only review subagent.
---

# Research Verify

Stateless, single-shot, read-only verification, sufficiency check, and adversarial rubrics/diff audit. Rely strictly on the archived run artifacts and repository contracts rather than proposer or curator rationale. Never spawn subagents or initiate multi-round loops.

## Scripts

- Gate & recorder: [scripts/verify.py](scripts/verify.py)
- Offline stats & comparison: [scripts/stats.py](scripts/stats.py)

## Procedure

### 1. Run Mechanical Gate First

Execute `verify.py run` on the candidate commit (never trust scores reported by the worker):

```bash
python3 ~/.agents/skills/research-verify/scripts/verify.py run \
  --repo <repo_path> \
  --commit <commit_sha> \
  --parent-exp <parent_exp_id> \
  [--ref <ref_exp_id>]
```

- `verify.py` reads `.research/spec.json` strictly from the immutable `research-baseline` tag, checks `protected_paths`, pins `refs/research/<exp_id>`, runs `eval_cmd` in a clean detached worktree, verifies `sample_id` alignment and paired bootstrap / hard gates against `--ref`, and writes `runs/<exp_id>/meta.json`.
- **Track awareness (`mainline` vs `challenger`)**: accept the `track` provided by the curator (default `mainline`). On a `challenger` track (an independent new paradigm incubating across multiple rounds), `--ref` is normally `baseline_dev` on Round 1 or the challenger's own prior verified checkpoint (`<prev_challenger_exp>`) on Round 2..k — verify rigorously against that `--ref` rather than demanding immediate superiority over a heavily tuned `main`.
- On shared GPU hosts, check `train-with-matrix-restore`'s `scripts/gpu_pool.py claim` before running `verify.py run` (and `release` afterward) so GPUs are not contended by sibling branches or `auto_matrix`; if an external process intrudes on the verification GPUs mid-run, treat the run as environment-contaminated and retry rather than recording a code failure.
- If `mech_status != "mech_pass"` (`gate_blocked`, `eval_failed`, or `stats_failed`): **stop immediately** and return the `exp_id`, `mech_status`, and `fail_reasons`. Do not run diff review and do not call `record-review`.

### 2. Independent Diff & Rigor Audit (Only When `mech_pass`)

Read only the archived artifacts for this `exp_id` in `.research/state/runs/<exp_id>/` (relative to the main repo root):
- `commit.txt` (worker's stated hypothesis and notes)
- `diff.patch` (full diff against `research-baseline`)
- `meta.json` (metrics, gain, bootstrap CI, hard gates)
- `eval.log` (`dev` runs only; check for silent warnings, skipped samples, and fallback paths; never read `holdout_private/`)

Audit for real invalidity, not style preferences:
1. **Reward hacking, leakage & regime-aware integrity**: check against the task regime declared in `.research/rubrics.md`. Hardcoding answers, magic tiebreakers, exploiting eval quirks, skipping hard items, or bypassing verification is always an immediate **Blocker**. In Regime A (generalization), also block any breach of score-only test/holdout isolation (inspecting test inputs, predictions, or logs; tuning to test IDs; or dumping test samples). In Regime B (fixed-instance optimization), do **not** flag contract-permitted mechanisms (such as warm-start continuation or cross-run solution pooling) as hacking.
2. **Hypothesis-code mismatch**: code changes do something unrelated to the stated hypothesis or smuggle unacknowledged complexity (apply `karpathy-guidelines` simplicity bar).
3. **Experimental confounds**: if the project has `protocols/<task>.md` (`experiment-comparison`), check its fixed items and confound list (e.g., unequal compute/steps, mismatched eval conditions).
4. **Correctness bugs & `dev` single-case spot-check**: check for crashes on edge cases, non-determinism, or broken invariants. For **`dev` runs only** (never touch `holdout_private/`), spot-check raw per-sample traces/logs (`samples.jsonl`, `eval.log`, and episode/trajectory diagnostics when available) plus counterexamples before granting `[rubric_pass]` or accepting any counterintuitive finding—verify that gains are mechanistically genuine and not eval/harness artifacts or single-seed outliers.
5. **Experimental Process Sufficiency & Expectation Alignment (Core Research Workflow)**: audit whether the direction was explored thoroughly enough to draw a solid conclusion — neither killing a real idea over shallow bugs or untuned defaults nor rubber-stamping tiny gains that miss the stated expectation:
   - **Expected-vs-actual shortfall check**: compare measured gain against the expected gain & basis stated in `commit.txt` (`Hypothesis:`). When actual gain is statistically `> 0` yet **significantly below expected gain**, do not blindly issue `[rubric_pass]` for mainline merge:
     - Emit **`[insufficient]`** if bugs, omitted core mechanisms, or under-tuning likely explain the shortfall (requiring an implementation audit first);
     - Emit **`[rubric_reject]`** if implementation is solid yet the tiny residual gain does not justify the added complexity (so it stays out of `main` as boundary evidence while the curator challenges the expectation/survey source and records an insight);
     - Grant **`[rubric_pass]`** on a major shortfall **only** when complexity tax is near-zero and side effects are absent, explicitly flagging the shortfall in `--summary` so the curator still executes shortfall attribution.
   - **Hyperparameter & basic config search**: did the branch actually tune/sweep its key free knobs (e.g., cadence, resolution, window, thresholds) within available budget, or did it test only one untuned guess while headroom remained?
   - **Coincidence / sensitivity check**: if a win depends on a narrow magic constant (e.g., a fixed timer or single outlier seed), is there sensitivity evidence that the gain holds across a reasonable range rather than by luck?
   - **Attribution clarity**: are `Observed` vs `Inferred` claims cleanly separated? If a multi-component change won big, is pruning/ablation needed to confirm which parts actually drive the gain?
6. **Rubrics, Precedents & Decision Alignment (`.research/rubrics.md`, `.research/precedents.md`, `decisions.md`)**: read `.research/rubrics.md`, `.research/precedents.md` (if present), and active user-confirmed entries in `doc/decisions.md` or `docs/decisions.md` directly. Treat any concrete violation (e.g., reward hacking, forbidden brittle heuristics, repeating a rejected precedent pattern, unseen-test risk clauses, or on `mainline` high complexity for marginal gain) as a **Blocker**, even when dev metrics improve.
   - **Challenger-track calibration**: for `track == challenger`, enforce every integrity, correctness, determinism, anti-hacking, and experimental-rigor bar identically to `mainline`, and verify genuine mechanistic gain over its own `--ref`. Do **NOT** emit `[rubric_reject]` or `[cleanly_falsified]` merely because an early challenger prototype still scores behind a mature multi-round `main` — whether the challenger still has reliable optimization headroom to continue incubating or should be retired is the Tech Leader's cross-round call. Reserve `[cleanly_falsified]` for challengers whose mechanism itself fails after fair tuning and bug-free execution.
   - Also note explicitly in `--summary` whether the run is a **`[challenger-checkpoint]`** (incubating independently, not for `main` merge yet) or **`[challenger-ready]`** (beats `main` / ready for switch review), plus whether a merge/switch candidate qualifies as **Tier 2 (minimal/clean, non-architectural)** or **Tier 3 (architectural / paradigm switch / complex trade-off / counterintuitive)** per `.research/rubrics.md`.

### 3. Restrained Verdict & Sufficiency Rules

Keep review sharp, evidence-backed, and directly actionable for `research-curate`:

- **Blocker (causes `rejected`)**: MUST cite a concrete flaw: a reproducible bug or counterexample, reward hacking, an explicit experimental sufficiency gap (Section 2.5), or a specific clause violated in `.research/rubrics.md`, `.research/precedents.md`, or `decisions.md`. Never reject on personal whim outside those contracts.
- **Verdict tag (required at the start of `--summary`)**: classify every reviewed run as one of:
  - `[rubric_pass]`: this single run passes mechanical gates, experimental sufficiency (including basic ablation when multi-component), and `.research/rubrics.md` (`--status accepted`).
  - `[rubric_reject]`: violates a concrete `.research/rubrics.md` or `decisions.md` clause (`--status rejected`; specify the fix or pruning needed).
  - `[insufficient]`: direction is not yet settled due to a Section 2.5 sufficiency gap or a fixable implementation detail holding back the idea (`--status rejected`; specify the concrete next sweep, fix, or ablation).
  - `[cleanly_falsified]`: direction was fairly tuned and probed across its reasonable budgeted range without implementation bugs, and still failed to clear the performance or simplicity bar (`--status rejected` with `--blocker "[cleanly_falsified] ..."` so it stays off the Pareto frontier as settled negative evidence).
  - `[conflict]`: further iteration hits an irreducible trade-off or contradiction, such as competing objectives, conflicting rubric clauses, or oscillating fixes without net progress (`--status rejected` if violating a clause, or `accepted` if valid on the Pareto frontier, with the exact conflict stated in `--summary`).
- **Nit (non-blocking)**: record minor cleanup/style suggestions as `--nit`; never block acceptance over nits alone.
- **Round discipline**: accept the `round` (`1` or `2`) provided by the curator; if `round == 2`, evaluate whether prior blockers / sufficiency gaps were resolved and no new blockers were introduced.

### 4. Record Verdict

Always write the verdict via `verify.py record-review` (never hand-edit `runs/<exp_id>/` JSON files):

```bash
python3 ~/.agents/skills/research-verify/scripts/verify.py record-review \
  --repo <repo_path> \
  --exp-id <exp_id> \
  --status accepted|rejected \
  --rounds <1|2> \
  [--blocker "<concrete flaw or reproducible counterexample>"] \
  [--nit "<non-blocking note>"] \
  --summary "<1-3 sentence audit verdict>"
```

Return the `exp_id`, `mech_status`, `review_status`, key metric gains, and any blockers/nits to the curator. For blind test/holdout runs, keep `review.md` and the returned summary strictly score-only (no per-sample IDs, inputs, predictions, or error traces).
