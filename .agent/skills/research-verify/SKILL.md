---
name: research-verify
description: Independently verify a candidate auto-research commit in a clean detached worktree using `verify.py`, then audit the diff from a fresh read-only perspective to catch reward hacking or hard flaws before recording `accepted` or `rejected`. Designed to be loaded by a clean, stateless, read-only review subagent.
---

# Research Verify

Stateless, single-shot verification and adversarial diff audit. Always run in a **fresh read-only context** that does not share the proposer's or curator's reasoning history. Never spawn subagents or initiate multi-round loops yourself (the curator owns the 1~2 round cap).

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

- `verify.py` reads `.research/spec.json` strictly from the immutable `research-baseline` tag, checks `protected_paths`, pins `refs/research/<exp_id>`, runs `eval_cmd` in a clean detached worktree, verifies `sample_id` alignment and paired bootstrap / hard gates, and writes `runs/<exp_id>/meta.json`.
- If `mech_status != "mech_pass"` (`gate_blocked`, `eval_failed`, or `stats_failed`): **stop immediately** and return the `exp_id`, `mech_status`, and `fail_reasons`. Do not run diff review and do not call `record-review`.

### 2. Independent Diff & Rigor Audit (Only When `mech_pass`)

Read only the archived artifacts for this `exp_id` in `../<repo>-research-state/runs/<exp_id>/`:
- `commit.txt` (worker's stated hypothesis and notes)
- `diff.patch` (full diff against `research-baseline`)
- `meta.json` (metrics, gain, bootstrap CI, hard gates)
- `eval.log` (check for silent warnings, skipped samples, fallback paths)

Audit for real invalidity, not style preferences:
1. **Reward hacking / leakage**: hardcoding dev-set patterns, magic tiebreakers, exploiting eval quirks, silently skipping hard items, or caching/leaking test answers.
2. **Hypothesis-code mismatch**: code changes do something unrelated to the stated hypothesis or smuggle unacknowledged complexity (apply `karpathy-guidelines` simplicity bar).
3. **Experimental confounds**: if the project has `protocols/<task>.md` (`experiment-comparison`), check its fixed items and confound list (e.g., unequal compute/steps, mismatched eval conditions).
4. **Correctness bugs**: crashes on edge cases, non-determinism, or broken invariants hidden by dev coverage.

### 3. Restrained Verdict Rules

Keep review sharp and bounded so it does not burn tokens on nitpicking:

- **Blocker (causes `rejected`)**: MUST cite a concrete, reproducible counterexample, exact file/line flaw, or explicit reward-hacking mechanism. Never reject on vague taste or speculative "could be cleaner" comments.
- **Nit (non-blocking)**: record minor cleanup/style suggestions as `--nit`; never block acceptance over nits alone.
- **Round discipline**: accept the `round` (`1` or `2`) provided by the curator; if `round == 2`, evaluate only whether prior blockers were resolved and no new blockers were introduced.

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

Return the `exp_id`, `mech_status`, `review_status`, key metric gains, and any blockers/nits to the curator.
