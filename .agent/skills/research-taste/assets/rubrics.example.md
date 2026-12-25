# Research Rubrics (`<project_name>`)

Project-specific qualitative preferences and non-numerical alignment contract paired with `.research/spec.json`. Used by `research-verify` for alignment review and by `research-curate` when deciding whether a topic continues, settles, or escalates. Protected path: never edit on experimental branches. Keep this file limited to stable evaluation criteria and project-specific conflict or escalation triggers; active Research Topics and round-by-round agendas live in `.research/state/topics.md`.

## 1. Task Regime & North-Star Target

- **Task regime**: `<Regime A (Generalization / Unseen-Test) | Regime B (Fixed-Instance Optimization / Search)>`
- **North-Star target**: `<concrete target metric / external SOTA tier / business goal against which topic expected gains are measured>`
- **Target-gap relevance bar**: `<when remaining gap to target is large, what minimum expected gain or downstream unlock justifies opening a topic vs. deferring low-ceiling polish>`

## 2. Simplicity & Complexity Bar

- **Preference**: Prefer minimal, clean mechanisms; reject complex additions that deliver only marginal or noisy gains.
- **Pruning expectation**: When a multi-component design brings a substantial win, prune suspected dead weight before adopting it as the main base (skip pruning only when cost clearly outweighs value).

## 3. Acceptable vs Forbidden Design Patterns

- **Preferred**: `<e.g., adaptive/model-driven mechanisms, clean abstractions>`
- **Forbidden**: `<e.g., dev-fitted brittle heuristics, magic thresholds, unreadable hacks>`
- **Unseen-test risk guardrails** *(only for failure modes the local dev/holdout suite cannot directly cover)*:
  - `<e.g., must remain valid under unseen scenario X / Y>`

## 4. Practical Gain Bar ("Worth Keeping" vs "Drop It")

- `<Define what counts as a meaningful gain worth added complexity vs marginal noise on this task>`

## 5. Task-Specific Non-Numerical Preferences

- `<Any deployment, interpretability, hardware-headroom, or domain preferences not captured by spec.json>`

## 6. Autonomy Boundary, Stopping & Escalation Triggers

- **Tier 1 — Silent Kill (no user interruption)**: cleanly falsified or dominated branches are pruned and archived in state logs; keep them off the executive briefing front page.
- **Tier 2 — Tech Leader Autonomous Direction, Challenger Incubation & Clean Merge**: Tech Leader autonomously diagnoses bottlenecks, refreshes external SOTA/paradigm research (`.research/state/landscape.md`), opens non-architectural `mainline` topics, and independently incubates multi-round `challenger` paradigm branches (leaving `main` and `.research/spec.json` untouched while evaluating headroom). Autonomous merge to `main` is allowed only when ALL hold: (a) clean, minimal, non-architectural change with zero complexity tax; (b) clean-context `research-verify` returns `[rubric_pass]` with single-case `dev` spot-check and zero `.research/precedents.md` violations; (c) passes external blind holdout gate (when configured below) with no OOD regression. Merge to `main`, clean up worktree, and update the briefing page.
- **Tier 3 — Must Escalate to User (and distill a new `P<n>` precedent afterward)**:
  - **Mainline paradigm switch / contract shifts**: promoting a settled `challenger` to dethrone/replace `main`, changing model family/system topology/core I/O protocol on `main`, touching protected paths, or relaxing hard gates / `spec.json` contracts.
  - **Trade-offs & anomalies**: score gains accompanied by noticeable complexity/risk, counterintuitive phenomena, `dev`-vs-holdout disagreement, or `[conflict]` verdicts.

## 7. External Holdout Gate & Executive Briefing Sink

- **External Holdout Path (score-only gate)**: `<path outside repo, or "none">`
- **Executive Briefing Page**: `<e.g., iWiki doc ID & URL, updated by Tech Leader on new round starts, Tier-2 merges, periodic 1-2h heartbeats during active runs, round convergence, or Tier-3 escalations>`
- **Dynamic Taste Precedents**: `.research/precedents.md` (read before starting or reviewing work; appended after user sign-offs/overrides).
