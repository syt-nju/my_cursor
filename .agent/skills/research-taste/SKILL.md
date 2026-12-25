---
name: research-taste
description: Codifies the user's cross-project research taste (genuine generalizable gain, simplicity over complexity, principled mechanisms over brittle patches), guides project-specific `.research/rubrics.md` elicitation (including autonomy boundaries and briefing target), and maintains the evolving taste precedent casebook (`.research/precedents.md`). Use when starting an auto-research project (`research-init`), recalibrating `.research/rubrics.md`, or recording a new user taste precedent after a sign-off or override.
---

# Research Taste, Rubrics & Dynamic Precedents

Numerical metrics (`spec.json`) measure whether a change moved a number; experimental rigor (`research-curate` / `research-verify`) ensures results are properly tuned and attributed. **Research taste** covers long-horizon, global value judgment that neither numbers nor generic methodology capture: what counts as **genuine, generalizable gain ("真实增长")** on the true final objective.

This skill holds:
1. The user's standing cross-project taste priors;
2. How to elicit `.research/rubrics.md` (stable ruler, autonomy boundary, and briefing sink);
3. How to grow the project's dynamic **Taste Precedents (`.research/precedents.md`)** from real user decisions.

## Asset

- Template project rubrics: [assets/rubrics.example.md](assets/rubrics.example.md)

## Standing General Research Taste

Both the **Tech Leader** (`research-curate`) and every **Algo Engineer** (topic worker) share these priors as their north star:

1. **Genuine Gain ("真实增长") Matched to Task Regime**
   - **Regime A (Generalization / Unseen-Test)**: optimize the **true final unseen test objective**, never dev-set score inflation. Always ask: *Does this mechanism generalize cleanly to unseen distributions, or is it merely fitting local dev quirks?*
   - **Regime B (Fixed-Instance Optimization / Search)**: optimize the **true end objective** via deterministic, rule-valid improvements without hardcoding answers or bypassing verifiers. Do **not** impose inapplicable ML generalization bans (such as forbidding warm-start continuation or cross-run solution pooling) when the project contract permits them.
2. **Simplicity Over Complexity (Occam's Razor)**
   - Prefer clean, minimal, unified systems over elaborate or split machinery; abstract the underlying problem before writing code.
   - Complex or counterintuitive designs must meet a **much higher bar**: adopt them only when backed by **clear, substantial improvement AND rigorous verification** (controlled confounds, single-case trace evidence, cross-case generality, clean code/harness audit). Never introduce complexity for marginal or weakly attributed gains.
   - When a multi-component design succeeds, prefer distilling/pruning it down to the minimal effective core (skip pruning only when cost clearly outweighs benefit).
3. **Principled & General Over Brittle Patches**
   - Prefer model-driven, adaptive, or first-principles mechanisms over ad-hoc heuristics, magic constants, or patches tuned to narrow dev quirks.
4. **Meaningful Signal Over Coincidental Wins**
   - Value repeatable, interpretable improvements over fragile or coincidental score bumps; kill noisy tricks early rather than carrying hidden risk into final evaluation.
5. **High-Priority Verification of Counterintuitive Phenomena**
   - Whenever an experiment produces a **counterintuitive phenomenon** (e.g., unexpected drops, mode reversals, strange asymmetries), treat it first as a **red flag to investigate rigorously**—not as a novel insight to adopt.
   - Trace single-instance raw logs on `dev`, audit evaluation harnesses, test for confounds/outliers, and verify independently until the root cause is mechanistically clear before drawing any conclusion.

## Dynamic Taste Precedents (`.research/precedents.md`)

Abstract adjectives ("keep it simple") drift over long runs; **real user precedents** anchor team judgment tightly.

- Store project precedents in `.research/precedents.md` (committed on `main`; read by Tech Leader, Algo Engineers, and `research-verify`; never edited on experimental branches).
- **When to append a new `P<n>` entry**: whenever the user makes a tough trade-off call, accepts or rejects a borderline proposal, or overrides a Tech Leader decision.
- **Keep each entry ultra-concise (4 lines)**:
  ```markdown
  ### P<n> <One-line principle distilled from this call>
  - **场景**：what dilemma or candidate appeared
  - **取舍**：what was chosen vs rejected
  - **理由**：core mechanism / generalization / simplicity rationale
  - **适用边界**：when this precedent applies (and when it does not)
  ```
- If user taste evolves later, mark the superseded precedent `已由 P<m> 取代` instead of silently deleting history. Promote cross-project precedents back into this skill's Standing Taste only when confirmed across multiple projects.

## Eliciting `.research/rubrics.md` (Project Start / Recalibration)

During `research-init` (or when recalibrating), run a brief targeted interview to surface task-specific preferences that numbers cannot capture (skip items already settled in `doc/decisions.md` / `docs/decisions.md`):

1. **Task Regime & North-Star Target**: Is this Regime A (unseen-test generalization) or Regime B (fixed-instance optimization)? What is the concrete North-Star target (e.g., SOTA/leaderboard tier or business bar) against which every topic's expected gain should be judged?
2. **Simplicity & Complexity Bar**: On this task, how strict is the complexity tax? What kinds of added machinery (extra models, threads, caches, heuristics) require a big gain to justify?
3. **Acceptable vs Forbidden Design Patterns**: Beyond what the test set already catches, what design patterns feel "wrong" or risky for this task (e.g., task-specific shortcuts when test data is hidden, brittle rules, unreadable hacks — vs. explicitly allowed Regime B mechanisms like warm-start or pooling)?
4. **What Counts as "Worth Keeping" vs "Drop It"**: Relative to the remaining gap to the North-Star target, where is the practical bar between a meaningful advance and marginal polish?
5. **Non-Numerical Domain Preferences**: Any task-specific preferences metrics do not reflect (e.g., runtime cleanliness, interpretability, deployment simplicity, headroom on real target hardware)?
6. **Autonomy Boundary & Escalation Triggers**: Confirm which clean, low-risk, verified wins the Tech Leader may auto-merge vs which changes must pause and escalate to the user (direction shifts, architectural changes, complex trade-offs, conflicts, or contract/target revisions).
7. **Holdout Gate & Briefing Sink**: Record the external holdout path (if any, used strictly score-only as the auto-merge generalization gate in Regime A; `none` for pure Regime B) and the target executive briefing location (e.g., iWiki doc ID & URL) so routine updates never clutter chat.

Draft `.research/rubrics.md` from [assets/rubrics.example.md](assets/rubrics.example.md) and present it to the user for explicit confirmation (never lock unconfirmed preferences). Keep `.research/rubrics.md` limited to stable evaluation criteria, autonomy boundaries, and briefing config; dynamic per-round Research Topics live in `.research/state/topics.md`, and evolving user taste cases live in `.research/precedents.md`.
