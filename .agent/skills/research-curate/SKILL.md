---
name: research-curate
description: "Act as the Research Tech Leader orchestrating an auto-research team: maintain external SOTA/paradigm awareness (`.research/state/landscape.md`), run dual-track research combining `mainline` refinement with independent multi-round `challenger` paradigm incubation (giving new paradigms room to iterate independently and dethrone `main`), enforce genuine generalizable gain ('真实增长') and Occam's razor against `.research/rubrics.md` and evolving `.research/precedents.md`, run clean-context `research-verify` plus score-only blind holdout gates, exercise tiered sign-off (silent kill, autonomous merge for clean low-risk wins, escalate major/controversial trade-offs), and publish clean executive briefings to iWiki. Use when running iterative research experiments or reviewing experiment progress."
---

# Research Curate (Tech Leader & Algo Engineer Team)

Main orchestrator for iterative auto-research. Runs directly in the execution environment (e.g. IDC CLI) without creating per-experiment handoff tickets; only use `task-handoff` as a coarse-grained wrapper when crossing machines/environments.

## Team Model & Shared North Star

- **Tech Leader (this orchestrator)**: cares exclusively about maximizing the **true final objective** (unseen test score in Regime A, or verified end score in Regime B) via **genuine gain ("真实增长")**. Owns per-round targeted research (`landscape.md`), target-aligned topic selection anchored by grounded expected gains, dual-track portfolio allocation (`mainline` exploitation vs. independent `challenger` paradigm incubation), compute allocation, shortfall attribution, tiered sign-off (Section 5), and executive briefing updates (Section 6).
- **Algo Engineers (per-topic persistent workers)**: each owns one abstracted research direction with a **researcher mindset** — diagnose and abstract root causes first, pursue genuine gain matched to the task regime, apply Occam's razor, and audit implementation fidelity whenever measured gains fall short of expectation.
- **Anti-Bias Guardrails**: even when Tech Leader and Algo Engineers share the same north star, Tech Leader NEVER self-audits in-context. Every merge candidate passes (1) clean-context `research-verify` (with `dev` single-case spot-check & `.research/precedents.md` audit) and (2) the external score-only blind holdout gate (when configured in `.research/rubrics.md`).

## Scripts & State Layout

- Summary & Pareto CLI: `~/.agents/skills/research-verify/scripts/stats.py`
- Verification CLI: `~/.agents/skills/research-verify/scripts/verify.py`
- Project contracts (committed on `main`, never edited on experimental branches):
  - `.research/spec.json`: immutable metrics & hard gates
  - `.research/rubrics.md`: stable qualitative criteria, Tier-1/2/3 autonomy boundary, external holdout path, and iWiki briefing target
  - `.research/precedents.md`: dynamic user taste casebook (`P1`, `P2`, ...) distilled from real user sign-offs and overrides
- State directory (gitignored under main repo root, shared across worktrees via git common dir): `.research/state/` (or `$RESEARCH_STATE_DIR`):
  - `runs/<exp_id>/`: immutable per-run directory (`meta.json`, `commit.txt`, `diff.patch`, `summary.json`, `review.json`, `review.md`; plus `eval.log` and `samples.jsonl` for `dev` runs only)
  - `holdout_private/<exp_id>/`: restricted raw `eval.log` and `samples.jsonl` for `holdout` runs (consumed internally by `verify.py` / `stats.py`, never read by agents or workers)
  - `landscape.md`: External SOTA/leaderboard tiers, distinct mainstream paradigms, real host hardware, known dead ends, and last-surveyed date (bootstrapped in `research-init`, refreshed per round by Tech Leader before opening new directions and after key experimental feedback)
  - `topics.md`: Tech Leader-maintained tree-structured Research Topics and worktree index (hierarchical IDs `T1` -> `T1.1`, track `mainline` | `challenger`, parent, status, active branch/worktree path, latest `exp_id`, merge SHA); keeps dynamic agendas out of `.research/rubrics.md`
  - `summary.md`: auto-refreshed Markdown table of all runs
  - `insights.md`: falsifiable experimental hypotheses
  - `experiments.md`: research log recording every proposed or run experiment's **Rationale (理由)**, **Expected Gain & Basis (预期收益与来源)**, **Hypothesis (假设)**, and **Conclusion (结论)**

## Loop Procedure

### 1. Read Current State

1. Refresh and read the global DAG summary:
   ```bash
   python3 ~/.agents/skills/research-verify/scripts/stats.py summary --repo . --write
   ```
2. Read `.research/state/landscape.md` (if present), `.research/state/topics.md` (if present), `.research/state/insights.md`, `.research/rubrics.md`, `.research/precedents.md` (if present), and the latest user-confirmed entries in `doc/decisions.md` or `docs/decisions.md` (`decision-log`). If `.research/rubrics.md` does not exist yet, load `research-taste` to elicit and confirm it with the user before dispatching branches.
3. **Per-round research survey & hardware grounding**:
   - **Research every round, not just at startup**: do not treat `.research/state/landscape.md` as a one-time startup artifact. **Before opening any new direction — and whenever experimental feedback reveals a new bottleneck or an unexpected result — run a focused targeted survey** (papers, strong open-source implementations, benchmarks, known failure modes) driven by the latest experimental evidence. Use the survey to judge whether a candidate direction is credible and to anchor its expected gain; update `.research/state/landscape.md` with new findings and debunked assumptions.
   - **Verify real host hardware**: check actual available CPU cores, GPUs, and disk headroom before relying on compute-dependent expectations or paradigms.
4. **Auto-housekeeping**: automatically prune and remove any leftover worktrees or temporary `exp/*` branches belonging to topics already marked `merged`, `falsified`, or `reverted` in `topics.md` (keep `incubating` challenger worktrees alive across rounds; never ask the user to remind you).
5. **Target-aligned topic selection & dual-track planning**: inspect recent `dev` failure cases, hardware/latency bottlenecks, `landscape.md`, `insights.md`, `.research/precedents.md`, and `decisions.md`, then plan topics in `.research/state/topics.md` anchored to the **North-Star Target** in `.research/rubrics.md`:
   - **Mandatory Expected Gain vs. Target Gap check**: every new topic (and `experiments.md` entry) MUST explicitly state:
     1. **Expected Gain & Theoretical Headroom** (concrete range + ceiling of the targeted bottleneck);
     2. **Grounded Basis / Source** (external empirical evidence from survey, or local error/redundancy ceiling decomposition — never invented);
     3. **Target-Gap Share (or Enabler Binding)**: how meaningfully this moves toward the North-Star Target. Reject low-ceiling polish whose theoretical headroom is negligible relative to the remaining gap while major gap drivers remain unaddressed.
   - **Enabler / infrastructure topics**: pure speedups, refactors, or tooling with ~0 direct gain are allowed **only** when explicitly bound to the downstream high-expectation direction(s) they unlock and their combined expected impact on the target gap.
   - **Contract-bottleneck hard stop (overrides continuous-autonomy grants)**: even when the user granted standing authorization to keep iterating without pausing, **eked-out tiny positive gains inside an old contract do NOT count as "able to continue"**. Whenever survey + expected-gain analysis shows that all feasible in-contract directions fall far short of the North-Star Target and every high-expectation direction is blocked by `.research/spec.json` itself (timeout, cold-start rules, compute or I/O constraints), **immediately pause and escalate via Tier 3** so the user can choose to revise the contract (`research-init` Step 5) or narrow the target.
   - **Dual-track portfolio (`mainline` vs. `challenger`)**:
     - **`mainline` track (exploit)**: improvements forked from current `main` whose expected gain is justified against the remaining target gap, benchmarked directly against current `main`.
     - **`challenger` track (explore / new paradigm)**: an independent, genuinely different mechanism or paradigm capable of closing a major share of the target gap, allowed to iterate for **multiple consecutive rounds on its own branch** without being forced to merge into or immediately beat a heavily tuned `main`. Never re-label incremental patches bolted onto `main` as challengers. Tech Leader may open and incubate `challenger` branches autonomously without blocking on user sign-off (since `main` and `spec.json` remain untouched during incubation); pause at Tier 3 only when a challenger is ready to **dethrone/replace `main`**, requires a contract/protected-path change, or hits an unresolved trade-off. Immediately refresh the iWiki briefing (Section 6) after opening or pivoting directions so the user can see what is running at any time.

### 2. Run Independent Research Topics in Parallel (Dedicated Worktree + Algo Engineer per Topic)

Spawn one dedicated, persistent Algo Engineer subagent and one isolated git worktree (`exp/<topic>` at `/tmp/wt-<topic>`) per active leaf topic in `.research/state/topics.md`, recording its track, branch, and worktree path in `topics.md` upon creation:

- **Parallel exploration discipline**: whenever compute allows multiple concurrent workers and a gap to external SOTA remains, avoid spending every slot on minor patches to `main`; keep at least one `challenger` paradigm track running in parallel so a mature `main` cannot starve paradigm discovery.
- **Track-specific branching & reference baseline**:
  - **`mainline` topic**: branch from current `main` (or its latest accepted `exp_id`); verify against current `main` (`--ref <main_exp_id>`).
  - **`challenger` topic (independent multi-round incubation)**: branch from clean `research-baseline` (or a minimal shared interface / upstream stage when building a composable Stage-2 paradigm) so the new paradigm is not crippled by legacy scaffolding. Keep the same branch and persistent Algo Engineer across multiple consecutive rounds:
    - Round 1 prototype verifies against `--ref baseline_dev` (or against `<main_exp_id>` when explicitly testing a Stage-2 module stacked after `main`).
    - Round 2..k iterations chain on the challenger's own history (`--parent-exp <prev_challenger_exp>` and `--ref <prev_challenger_exp>`), proving genuine self-improvement per round without prematurely killing an early prototype just because it has not yet caught a 15-round tuned `main`.
- **Asynchronous execution**: topics run concurrently without blocking on sibling topics. As soon as any topic returns a commit SHA, trigger independent verification (Section 3) right away.
- **On-demand GPU sharing**: each worker and verifier claims GPUs right before running probes, evals, or verification via `train-with-matrix-restore`'s `scripts/gpu_pool.py` (`status` / `claim`) and calls `release` immediately afterward; `.research/state/runs/<exp_id>/` is lock-free per run.
- **Researcher discipline & per-direction self-iteration**: instruct each Algo Engineer to abstract the underlying problem first, aim for **genuine generalizable gain ("真实增长")** with Occam's razor, run a cheap probe/tuning loop before submitting, inspect `dev` traces to rule out bugs or single-seed luck, log the probe summary in the commit `Notes:`, and submit the minimal effective core to `verify.py`.
- **Clean attribution**: prefer minimal changes so effects are attributable; when a multi-component change wins, prune dead weight down to the minimal effective core per `.research/rubrics.md`.
- **Score-only test/holdout barrier**: test and holdout splits output aggregate scores and verdicts only. Never pass holdout paths or per-sample details/logs to workers, record them in shared memory (`experiments.md` or `insights.md`), or feed them back into optimization; keep worker error analysis on `train`/`dev`.

For each new topic branch:
1. Create an isolated worktree from the chosen start commit (`main` for `mainline`; clean `research-baseline` or clean stage boundary for `challenger`):
   ```bash
   git worktree add -b exp/<topic> /tmp/wt-<topic> <start_commit>
   ```
2. Write a short **Algo Engineer brief** (do NOT dump raw logs or full history into the prompt):
   - Track (`mainline` or `challenger`), worktree path, branch name, parent `exp_id`, and reference `ref_exp_id`
   - Abstracted problem, hypothesis, **grounded expected gain & basis** (and enabler-target binding if applicable), relevant external paradigm notes from `landscape.md`, and generalization/integrity goal ("真实增长" + Occam's razor)
   - 2 to 5 specific file paths to read on demand (`.research/rubrics.md`, `.research/precedents.md`, `<decisions_md>`, relevant `landscape.md` section, plus relevant `dev` `runs/<dev_id>/` files and `insights.md` lines)
   - Return the candidate commit SHA when ready (with expected gain & basis in `Hypothesis:`), adhering to `AGENTS.md`, `.research/rubrics.md`, `.research/precedents.md`, and `<decisions_md>`
3. For long-running training or data jobs inside a worker, apply `long-task-monitor`.

### 3. Independent Verification & Sufficiency/Headroom-Governed Continuation

Never trust an engineer's self-reported score. Continuation and stopping follow experimental sufficiency, remaining headroom judgment, `.research/rubrics.md`, and `.research/precedents.md`:

1. **Mandatory isolated subagent (anti-bias)**: NEVER judge `.research/rubrics.md` / `.research/precedents.md` compliance or experimental sufficiency inline in the Tech Leader or worker context. Always launch a **fresh, clean, read-only subagent** loading `research-verify` with neutral inputs only (`repo`, `commit_sha`, `parent_exp_id`, `ref_exp_id`, `track`, `round`). Do not leak prior opinions on whether the branch should pass or merge.
2. If `mech_status != "mech_pass"`, record the failure as evidence; if the cause is a fixable bug, config issue, or environment issue, message the same Algo Engineer (`send_message`) to fix and re-submit rather than abandoning the direction.
3. **Shortfall attribution ladder & continuation decision** (no fixed round cap):
   - **When actual gain falls significantly below grounded expected gain** (even if statistically `> 0`), do **NOT** immediately abandon the idea or auto-merge it as a routine win. Diagnose in strict causal order:
     1. **Check implementation first**: audit for bugs, missing core mechanisms from the surveyed method, under-tuned parameters, or mismatched compute/hardware assumptions — if found, message the same Algo Engineer (`send_message`) to fix and re-verify before judging the direction.
     2. **Check method-task fit**: once implementation fidelity is confirmed, determine whether the method hits a real structural ceiling under this task's scale or constraints.
     3. **Challenge the expectation source itself**: interrogate whether the external survey/report relied on a weaker baseline, different protocol/compute regime, or questionable claims — or whether the local headroom estimate was wrong. Distill the verified root cause into a falsifiable `insight` in `insights.md` and correct `landscape.md`, then pivot rather than clinging to a capped direction.
   - **`[rubric_reject]` or `[insufficient]` (continue or retire)**: message the same Algo Engineer (`send_message`) to fix implementation blockers/sufficiency gaps and re-verify, or retire with a clear `insight` once shortfall attribution confirms the direction is genuinely capped.
   - **`[rubric_pass]` on a `mainline` track (quick follow-up or `converged`)**: if `dev` still exposes obvious, simple improvements (a small bug, a clearly off parameter, or a straightforward `dev`-exposed issue), message the engineer for a quick follow-up fix and re-verify on the same branch. Otherwise mark the node `converged` in `topics.md` and route it to **Tiered Sign-Off (Section 5)**. Fork a child topic (`T<n>.<m>`) for distinct new ideas.
   - **`[rubric_pass]` on a `challenger` track (multi-round headroom review — do NOT prematurely kill or force-merge)**:
     Run offline paired comparison against current `main` (`stats.py compare --repo . --cand <challenger_exp> --ref <main_exp>`) and judge **trajectory + remaining expected headroom toward the North-Star Target**:
     - **Still has clear, reliable headroom (`incubating`)**: if the challenger is making strong round-over-round gains aligned with its expected trajectory, winning complementary subsets of `dev`, and error analysis reveals concrete unexploited algorithmic levers, do NOT merge into `main` yet and do NOT kill it just because absolute score still trails `main`. Keep the worktree alive, record the verified checkpoint, run targeted follow-up survey if needed, and message the same Algo Engineer (`send_message`) to run the next major iteration chained from `<challenger_exp>`.
     - **Ready to dethrone or compose with `main` (`converged`)**: once the challenger beats `main` outright (or beats `main` substantially as a clean Stage-2 / hybrid composition), mark `converged` and route it to **Section 5** to replace/upgrade `main`.
     - **Exhausted headroom (`falsified`)**: kill a `challenger` once shortfall attribution confirms its mechanism has flattened far below expected headroom with **no credible algorithmic lever left** to catch or complement `main`. Mark `falsified` in `topics.md`, record the explicit ceiling/boundary & expectation-audit `insight` in `insights.md` & `experiments.md`, update `landscape.md`, and clean up the worktree.
   - **`[cleanly_falsified]` (Tier 1 silent kill, `falsified`)**: do not merge into `main`; mark `falsified` in `topics.md`, clean up its worktree and branch (step 4), record the clear boundary & expectation-audit insight in `insights.md` / `experiments.md`, and keep it off the executive briefing front page.
   - **`[conflict]` (Tier 3 escalate, `conflict`)**: pause iteration and escalate the concrete trade-off or contradiction to the user via the executive briefing (Sections 5–6).
4. **Worktree cleanup**: keep a topic's worktree alive while `active` or `incubating` (including multi-round challenger iterations and follow-up fixes). Once a topic is `falsified` or `merged`, remove the temporary worktree and branch (`git worktree remove` + `git branch -D`) and set `Branch / Worktree` in `topics.md` to `cleaned`. Permanent traceability stays in `refs/research/<exp_id>` (and the merge commit SHA on `main`).

### 4. Update Memory (`landscape.md`, `topics.md`, `experiments.md` & `insights.md`)

Only the Tech Leader writes `landscape.md`, `topics.md`, `experiments.md`, and `insights.md`, single-threaded, to avoid file races.

Keep `.research/state/topics.md` as a concise **topic tree + branch/worktree index** whenever a node is opened, branched into a sub-problem, converged, merged, falsified, or paused on conflict:

```markdown
| ID | Track | Topic | Parent | Status | Branch / Worktree | Latest / Merge |
| --- | --- | --- | --- | --- | --- | --- |
| `T1` | `mainline` | `<track>` | `main` | `active` | `exp/t1-...` (`<wt_path>`) | `<exp_id>` (`<verdict>`) |
| `T2` | `challenger` | `<new paradigm>` | `research-baseline` | `incubating` | `exp/t2-...` (`<wt_path>`) | `<exp_id>` (`[challenger-checkpoint]`, gap vs main) |
```

Follow the index table with brief per-node `Scope`, `Expected Gain & Basis` (vs. remaining North-Star target gap), and current-state notes (`active` | `incubating` | `pending_rerun` | `converged` | `merged` | `falsified` | `conflict`). For `incubating` challengers, note the latest self-gain slope, gap/complementarity vs `main`, and remaining expected headroom.

For **every** experiment branch, log `Rationale` and `Hypothesis` before dispatch, and fill `Result` and `Conclusion` right after verification (including failed or rejected runs):

```markdown
### E<n> <Short title> (`<exp_id>` | parent: `<parent_exp_id>` | branch: `exp/<topic>`)
- **Problem / Track**: which abstracted research problem this targets
- **Rationale (理由)**: why this design is worth testing (diagnostic evidence / targeted survey findings / expected mechanism)
- **Expected Gain & Basis (预期收益与来源)**: expected improvement, theoretical headroom, share of remaining gap to North-Star target (or downstream direction unlocked), and explicit source (survey evidence or local ceiling calculation)
- **Hypothesis (假设)**: specific falsifiable prediction on target metrics, latency/gates, and expected side effects
- **Result**: `mech_status`, `review_status`, key metrics & CI vs parent (and actual vs. expected gap)
- **Conclusion (结论)**: confirmed / shortfall-attributed / falsified / inconclusive, root cause (implementation check → method fit → survey/basis reliability), and what follow-up or insight it unlocks or rules out
```

Keep `insights.md` entries crisp and falsifiable:

```markdown
### I<n> <Claim in one sentence>
- Evidence: `<exp_id>`, `<exp_id>`
- Scope / Boundary: when this holds and when it does not
- Status: active | falsified by `<exp_id>`
```

- Every insight must point to concrete `exp_id`s.
- **Solid claims only (`Observed` vs `Inferred`)**: strictly separate what was directly observed from what is inferred. Never attribute a multi-variable gain/loss to one component without a controlled ablation; mark confounded findings `tentative` and name the cheapest follow-up experiment that would resolve the confound.
- When new data overturns an older insight, mark the old entry `falsified by <exp_id>` instead of deleting history.
- Do **not** put user-confirmed project rules or scope changes here; record those in `doc/decisions.md` or `docs/decisions.md` via `decision-log`. Do **not** put user taste precedents here; record those in `.research/precedents.md` via `research-taste`.

### 5. Deduplicate, Holdout-Gate & Tiered Sign-Off

1. Compute the current valid dev frontier and deduplicate near-identical tweaks:
   ```bash
   python3 ~/.agents/skills/research-verify/scripts/stats.py pareto --repo . --split dev
   ```
   Use `stats.py compare --repo . --cand <exp_a> --ref <exp_b>` for offline paired comparison without re-running eval.
2. **Route every settled topic through the 3-tier autonomy boundary in `.research/rubrics.md`**:
   - **Tier 1 — Silent Kill (`falsified` / strictly dominated)**: already cleaned up in Section 3. Do NOT interrupt the user or clutter the briefing front page.
   - **Tier 2 — Tech Leader Autonomous Merge (clean, minimal, non-architectural wins)**:
     Allowed ONLY when ALL conditions hold:
     1. Minimal, clean, non-architectural change (no model swap, no paradigm/protocol change, no major new subsystem/complexity tax);
     2. Gain is commensurate with the stated expectation (a run whose gain is `> 0` yet far below expected gain must NOT auto-merge unless complexity tax is near-zero and shortfall attribution is complete);
     3. Clean-context `research-verify` returned `[rubric_pass]` (rated Tier 2, with `dev` single-case spot-check and zero `.research/precedents.md` violations);
     4. **Generalization gate**: if `.research/rubrics.md` configures an external blind holdout path (Regime A), run the score-only holdout check first (skipping only for pure behavior-invariant engineering/speedups backed by unit tests):
        ```bash
        python3 ~/.agents/skills/research-verify/scripts/verify.py run --repo . --commit <sha> --holdout <external_path>
        ```
        Holdout must show no OOD regression and no `dev`-vs-holdout contradiction (if it disagrees or looks counterintuitive, automatically upgrade to **Tier 3**!).
     - **Merge procedure**: run `deslop` on the diff, merge the verified commit into `main` (if integration edits are required, re-run `verify.py` before finalizing), update `topics.md` (`Status: merged`, merge SHA), clean up the worktree/branch, and update the executive briefing (Section 6).
   - **Tier 3 — Escalate to User (and dynamically evolve `.research/precedents.md`)**:
     Pause and request user sign-off ONLY for:
     1. **Contract or target bottleneck** (highest-priority blocker, overriding continuous-autonomy grants): all feasible in-contract directions have negligible expected gain relative to the North-Star Target, while high-expectation directions require revising `.research/spec.json` / `.research/rubrics.md` / `eval/` or narrowing the target;
     2. A settled `challenger` replacing/dethroning `main` (unless pre-authorized in `decisions.md`), architectural/paradigm/model-family/interface shifts on `main`, protected-path edits, or hard-gate/contract revisions (`spec.json`);
     3. Complex trade-offs (score gain with noticeable complexity/risk), counterintuitive phenomena, `dev`-vs-holdout contradictions, or `[conflict]` verdicts.
     - When presenting Tier-3 items (both in chat and in iWiki): assume the user is a **cold reader lacking recent experiment context** — avoid project jargon, internal shorthand, raw code identifiers, and abstract labels. In chat, present **one topic at a time**; lead with a **concrete before-vs-after example** (e.g., actual old vs new input/output or behavior) so the change is obvious in 5 seconds, then cover in plain language: (1) what changed and why, (2) measured effect, stability & concrete example of any side effect/risk, (3) key trade-off or alternatives dropped, and (4) the concrete options to choose from. Keep diffs, run IDs, and granular ablation tables hidden unless asked.
     - **Dynamic Taste Calibration**: after the user resolves any Tier-3 decision (or overrides a Tier-2 autonomous merge), immediately distill the call into a concise `P<n>` entry in `.research/precedents.md` (`research-taste`) so future Tech Leader / Algo Engineer / Verifier decisions tighten toward the user's taste, and record settled rules/architecture decisions in `decisions.md` (`decision-log`).

### 6. Executive Briefing Output (iWiki First, Event-Driven + Periodic)

Whenever `.research/rubrics.md` specifies an iWiki briefing page (`doc_id` / URL), load `iwiki-doc` and update that page (`iwiki-cli update <doc_id> --file <md>`) on BOTH triggers so the user always sees fresh status whenever they check:
- **Event-driven updates**: immediately after (a) opening new directions, (b) landing a Tier-2 autonomous merge, (c) completing a round, or (d) hitting a Tier-3 escalation.
- **Periodic heartbeat during active runs**: while long-running directions are active, schedule a low-frequency periodic update (e.g., every 1–2 hours via `schedule` or after each verification wave) refreshing the top timestamp and live status of active tracks (cancel the heartbeat once the run settles).

- **Front-page structure (strict, 30-second scan, plain human Chinese)**:
  - Header line: `最后更新：YYYY-MM-DD HH:MM` + current run state (`运行中` / `待拍板` / `已收口`).
  1. **一、待你拍板**：若无则一行写明「当前无待拍板事项」；若有，只放 1～2 个真正需要拍板的选择。**默认读者缺少近期实验上下文、看不懂内部黑话或抽象概括**：每项必须先给 1 组「改前 vs 改后」的具体例子（如真实旧输出 vs 新输出、旧行为 vs 新行为）让人一眼看懂到底改了什么，再把副作用/隐患用具体会出什么错的场景说透，最后用大白话写清利弊与可选方案。
  2. **二、当前主干现状与外部标尺**：当前主干真实表现（含验证集、盲测及与 `landscape.md` 外部 SOTA/主流档位的差距）+ 本轮团队直接合入了什么、真实收益多少。
  3. **三、在研主干与独立挑战轨**：当前全局最大短板；主干精修与各个 `challenger` 独立新范式分别走到哪一步（迭代轨迹、距主干差距、剩余可挖优化空间判断）。
  4. **不污染首页**：被毙掉的死胡同、细碎试错、原始日志、代码变量名与内部 run ID 一律不上首页（留存在本地 `.research/state/` 或按需挂子页归档）。
- **Chat notification**: after updating iWiki, keep the chat message to 2–3 crisp lines stating whether anything needs the user's decision plus the clickable iWiki link.
