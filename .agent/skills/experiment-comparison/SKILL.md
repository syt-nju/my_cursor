---
name: experiment-comparison
description: Design, dispatch, and review controlled training or evaluation comparisons (arms that differ in one variable) under a per-task protocol file `protocols/<task>.md` in the project, which fixes the selection sets and metric, constraints such as forgetting guardrails, the tunable whitelist, the per-arm budget, the test-set policy, and acceptance and conclusion rules. If the task's file is missing or incomplete, asks the user until every field is settled. Use only when the user names this skill.
disable-model-invocation: true
---

# Experiment Comparison

A comparison is only as solid as its protocol: every arm gets the same tuning
chance under the same budget, selection never sees the test set, and every
trial is reported. Rules differ by task (what counts as better, what may not
get worse), so each task has its own protocol at
`<project root>/protocols/<task>.md`. This skill never invents them.

## Step 0: Load the task's protocol

1. Identify the task the experiment serves (for example, `query_cls`). If it
   is unclear or no protocol exists for it yet, ask the user which task and
   what to name its file.
2. Read `protocols/<task>.md` and run:

   ```bash
   python3 <this skill>/scripts/check_protocol.py protocols/<task>.md
   ```

3. If the file is missing or the check fails, settle it with the user before
   anything else:
   - Start from [references/protocol-template.md](references/protocol-template.md).
     Fill what earlier user-confirmed decisions already settle and cite them;
     mark everything else `待确认`.
   - Ground each proposal in earlier results when they exist: the observed
     metric values, their noise on the selection set, and which earlier runs
     would pass or fail a proposed threshold.
   - Ask about the `待确认` fields with AskQuestion, a few at a time, each
     with a recommended option and a one-line trade-off. Repeat until the
     checker passes. Never fill a field with a value the user has not
     confirmed.
   - Show the finished file to the user, then commit it.
4. If the project keeps a decision log, record adopting or changing a
   protocol as a decision entry that points to the file. The file holds the
   operative rules; the log holds the reasons.
5. Never loosen a protocol for an experiment in flight. A change applies to
   experiments dispatched after it, and the user must confirm it first.

## Step 1: Design

- Write down the question and, for each hypothesis, the outcome each arm
  should show if it holds, before anything runs. If no outcome can tell the
  hypotheses apart, redesign.
- Classify the experiment with the protocol's 适用范围: a method comparison
  (the tuning whitelist applies) or a mechanism test (a training setting is
  the variable itself, so it stays fixed and is not tuned). Ask if unclear.
- Arms differ in exactly one variable. Go through the confound list below
  and either remove each confound (for example, match optimizer steps) or
  name it in the ticket as a known limitation.
- Reuse earlier arms only if they were produced under the same protocol
  version and selection rule.

## Step 2: Ticket clauses

When the project uses task-handoff tickets, the ticket carries:

- `依据`: the task's protocol file (with its commit) and the relevant
  decisions.
- Per arm: the fixed items, the selection rule and constraints, and the
  whitelist and budget, all by reference to the protocol. Do not restate
  them as new rules.
- Executor obligations:
  - Keep a trial log with every trial, using the table below, and keep each
    budget counter current.
  - Freeze each arm's pick by the selection rule and constraints first.
    Then run the test set once, on the picks only, reporting aggregate scores
    and paired intervals only (never feed case-level test details back into
    tuning).
  - When a budget runs out, report the best eligible pick so far. If no
    candidate passes the constraints, report that and stop. Never extend a
    budget or relax a constraint.
- The protocol's acceptance checks, as the ticket's acceptance criteria.

Trial log:

| 组 | 试验 | 配置（只写白名单内的项） | 步数 | checkpoint | 选择指标 | 约束是否满足 | 其他选择集指标 | 是否选中 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |

## Step 3: Review

1. Compliance:
   - Budgets are within limits.
   - Every trial is listed.
   - The pick satisfies the constraints and matches the selection rule
     (recompute both from the logged numbers).
   - The test set was read once, on the picks only.
   - Fixed items did not change, and the acceptance checks pass.
2. Analysis: compare arms per item on identical item keys, using the
   protocol's significance method and evaluation conditions (for example,
   temperature). Report each effect with its interval. Remember that any
   set used for selection or constraints reads optimistically for the pick.
3. Claims:
   - State the scope: sets, seeds, and budget.
   - Separate what was observed from what was inferred.
   - For each unresolved confound, name the cheapest experiment that would
     resolve it.
4. Write the findings in the ticket review. Write a decision entry only if
   the user confirms a new rule.

## Confounds to check in every design and review

- **Unequal optimizer steps.** Equal epochs over different amounts of data
  give different step counts. Under Adam, and especially with per-step
  gradient clipping, each step moves roughly one learning rate regardless of
  what is in the batch, so extra low-loss data adds steps driven by the
  dominant data. Match the steps, or vary them on purpose.
- **Added data the starting model already learned.** Check the starting
  model's training recipe and data provenance. Replaying data it already fit
  is a much weaker intervention than intended.
- **Upsampling.** Repeating a small set amplifies the step effect and
  memorization.
- **Unequal selection effort.** One arm tuned and the other not.
- **Different evaluation conditions.** Temperature or calibration, context
  limits that silently drop or skip records, or different subsets. Compare
  on the same item keys at the same conditions.
- **Noisy selection metrics.** Binned metrics such as ECE on a few hundred
  items can vary more than the gap between candidates. Estimate the noise
  (for example, by bootstrap) before using one to choose.
- **Training-loss knees.** At an epoch boundary, a drop in training loss is
  memorization. Select on the held-out metric.
- **Soft-target loss floors.** A soft target's entropy is a loss floor that
  produces no gradient, so loss levels across data mixtures are not
  comparable.
- **Replay coverage.** Replay protects only the capabilities its data
  covers. It does not protect skills from other training stages.
- **Single seed.** Differences on the order of run-to-run noise stay
  unresolved. The protocol states the seed policy.

## Resources

- [references/protocol-template.md](references/protocol-template.md): the
  required sections, with guidance. Read it when creating or completing a
  protocol.
- `scripts/check_protocol.py`: checks that every required section is present,
  non-empty, and free of `待确认`.
