## Auto-Research Worker Rules

- Protect `main`: do all experimental edits in an isolated `git worktree` on a dedicated branch; never commit directly to `main`.
- Protected paths: never modify paths listed in `.research/spec.json`'s `protected_paths` (including `.research/spec.json`, `.research/rubrics.md`, `.research/precedents.md`, `AGENTS.md`, `eval/`, and configured shared-library directories). Changes there require an explicit PR and human merge.
- Test/holdout isolation & integrity: whenever holdout/unseen test splits are configured (Regime A), test/holdout splits output aggregate scores and verdicts only — never inspect their inputs, predictions, `holdout_private/`, `samples.jsonl`, or eval logs, and keep case-level error analysis on `train`/`dev`. For fixed-instance optimization (Regime B), follow the exact rule-integrity boundaries in `.research/rubrics.md`.
- No direct state edits: never edit any file under `.research/state/` (such as `runs/`, `landscape.md`, `summary.md`, `topics.md`, `experiments.md`, or `insights.md`). Read only the historical diagnostic/dev `runs/<exp_id>/` files and `landscape.md` / `insights.md` sections referenced in your task brief.
- Shared GPUs: on shared GPU hosts, claim GPUs via `train-with-matrix-restore`'s `scripts/gpu_pool.py` (`status` / `claim`) right before probes or evals and `release` immediately afterward.
- Structured commit message: before requesting verification, commit your changes with a clear Markdown commit body containing:
  - `Hypothesis:` what you expect to improve, why, and the **expected gain & grounded basis** (external survey evidence or local bottleneck/headroom estimate)
  - `Changes:` concise list of modified logic
  - `Notes:` key observations, failed sub-attempts, caveats — and if measured gain falls well short of expected gain, explicit root-cause check results (implementation/bug audit → method-task fit → basis/survey reliability)
- Follow `karpathy-guidelines`: keep edits minimal, surgical, and free of speculative hacks or magic numbers tuned to specific dev examples.
- Independent verification: do not self-certify scores as accepted; submit your commit SHA to the curator/verifier for clean-worktree re-run and diff audit.
- Decision log: whenever the user confirms a rule, scope, evaluation, or method/architecture decision (or settles a question during review/sign-off), record a numbered `D<n>` entry in the project's `decisions.md` via `decision-log` before ending the turn.
