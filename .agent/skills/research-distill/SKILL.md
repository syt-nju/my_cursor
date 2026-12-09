---
name: research-distill
description: Manually triggered at project milestones to scan experimental branches for stable, repeatedly reused code modules, propose extraction into a shared common repository via human-approved PR, update a minimal `TOOLS.md` catalog, and capture workflow improvements back into `research-*` skills. Pure skill with no extra scripts.
---

# Research Distill

Low-frequency, human-triggered milestone review (e.g., after a version/model delivery). Keeps reusable engineering components from rotting across project copies without building heavy automated scanners.

## Procedure

### 1. Scan Cross-Branch Stable Code (Native Git Only)

Inspect the task repo and pinned experiment history using native git commands (`git log`, `git diff`, `git for-each-ref refs/research/`):
- Look for logic repeatedly copied, reused, or kept unchanged across multiple accepted branches (e.g., data rewriting/filtering helpers, prompt/parser utilities, evaluation adapters, common plotting/formatting helpers).
- Check `../<repo>-research-state/insights.md` and `summary.md` to confirm which modules survived real runs rather than dead-end branches.
- Also check whether any project-specific workarounds revealed recurring friction in `research-init`, `research-curate`, or `research-verify`.

### 2. Propose Extraction List for Human Sign-Off

Present a concise table to the user before moving any code:

| Candidate module | Current path(s) | Reused across | Proposed shared-repo target | Risk / coupling notes |
| --- | --- | --- | --- | --- |

Wait for the user to approve which items to extract (do not auto-promote speculative or single-use code; follow `karpathy-guidelines`).

### 3. Extract via Clean PR & Update Minimal Catalog

For each user-approved item:
1. Run `deslop` on the extracted code to strip experiment-specific scaffolding and AI slop.
2. Prepare a clean branch / PR against the target shared common repository with minimal focused interfaces and unit tests; replace local duplicates in the task repo with module imports only if the user wants immediate migration.
3. Update a concise `TOOLS.md` catalog (1 line per tool: name, import/path, one-sentence purpose, owner/repo) so future projects and `research-curate` can discover existing utilities before re-implementing them.
4. If workflow lessons justify tightening `research-*` skills, propose the exact minimal diff for user approval.
5. If extraction establishes a new cross-project standard or retires an old local helper, record a `Dxx` entry via `decision-log`.
