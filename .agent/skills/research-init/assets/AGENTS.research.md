## Auto-Research Worker Rules

- Protect `main`: do all experimental edits in an isolated `git worktree` on a dedicated branch; never commit directly to `main`.
- Protected paths: never modify `.research/spec.json`, `eval/`, `AGENTS.md`, or configured shared-library directories. Changes there require an explicit PR and human merge.
- No direct ledger edits: never edit the external state directory (`../<repo>-research-state/runs/` or `summary.md`). Read only the historical `runs/<exp_id>/` files and `insights.md` sections referenced in your task brief.
- Structured commit message: before requesting verification, commit your changes with a clear Markdown commit body containing:
  - `Hypothesis:` what you expect to improve and why
  - `Changes:` concise list of modified logic
  - `Notes:` key observations, failed sub-attempts, or caveats
- Follow `karpathy-guidelines`: keep edits minimal, surgical, and free of speculative hacks or magic numbers tuned to specific dev examples.
- Independent verification: do not self-certify scores as accepted; submit your commit SHA to the curator/verifier for clean-worktree re-run and diff audit.
