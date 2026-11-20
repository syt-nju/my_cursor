---
name: task-handoff
description: Hand-off protocol between a dispatcher agent that lacks an environment and an executor agent that has it (a GPU host for training, serving, deployment tests, or benchmarks; an IDC host for Model Router, MCP, internal services, or IDC-only storage such as `/apdcephfs_tj31/`), using Markdown task tickets in the project's handoff/tasks/. Use on the dispatcher side to write, review, re-dispatch, cancel, or close a ticket; use on the executor side when told to claim or execute a ticket (e.g. "领取 T003").
---

# Task Handoff

The dispatcher and executor share the repository storage at the same path but
have no other channel. Work passes through one Markdown ticket per task; the
user starts the executor manually on its host.

## Roles

- Dispatcher (local agent): writes code and tickets, reviews artifacts, closes
  tickets. Experiment content (hyperparameters, models, prompts, extra
  experiments) is settled with the user on the dispatcher side; the ticket is
  authoritative.
- Executor (GPU or IDC agent): claims a ticket, runs it, appends feedback.
- User: starts the executor; answers resource questions (busy GPUs, which
  host, Matrix pause, model ID, concurrency, cost) directly on the executor
  side.

## Tickets

- Location: `handoff/tasks/` in the project, or in the sub-project that owns
  the work (e.g. `ner_bench/handoff/tasks/`). Create it on first use. An
  optional `handoff/README.md` beside it holds project-specific constraints and
  overrides this skill where they differ.
- One file per task: `T<3-digit number>_<short_english_name>.md`, created from
  [assets/TEMPLATE.md](assets/TEMPLATE.md). Paths inside are relative to the
  repository root.
- Numbers are a shared namespace: other agents create tickets in the same
  directory concurrently, so never infer the next number from this
  conversation. Run `ls handoff/tasks/` immediately before writing a ticket,
  take the next free number, and run it again just before committing — a
  number free at the start may be taken by then. When creating several
  tickets at once, allocate all their numbers from that one listing.
- On a collision, the ticket that has not been dispatched yet yields and is
  renumbered with `git mv`; if both are already dispatched, the later 创建时间
  yields. Renaming means: the file, the `# T<number>` title, and the run
  directory pattern in the spec. Run directories and model directories that
  the executor already created keep their old names — rename nothing under
  `data/runs/` or on IDC storage, and say so in the ticket. Record the change
  as a first line above `- 状态`, e.g. `- 原编号 T033，与 <other ticket> 撞号，
  <date> 改为 T035；<what was kept under the old name>`.
- Each section has one writer:
  - "任务说明" (task spec): dispatcher only. If the executor finds an error, it
    reports it in feedback instead of editing the spec. Re-dispatches append
    a dated note to the spec, not a rewrite.
  - "执行反馈" (feedback): executor only, appended by timestamp, never
    rewritten.
  - "派发方复核" (review): dispatcher only.
- List all tickets: `rg '^- 状态' handoff/tasks`.

| 状态 | Set by | Meaning |
| --- | --- | --- |
| 待领取 | dispatcher | ready to claim |
| 进行中 | executor | claimed and running |
| 阻塞 | executor | cannot continue; feedback gives the cause and a reproduction command |
| 待复核 | executor | acceptance milestone reached; artifacts await review |
| 已关闭 | dispatcher | review passed, or ran and was then superseded or abandoned |
| 已取消 | dispatcher | never needed to run (with the reason) |

Update the "最后更新" line on every status change.

## Executor environments

| Environment | Follow | Extra rules |
| --- | --- | --- |
| GPU host | `.cursor/skills/train-with-matrix-restore/SKILL.md`; for long jobs `.cursor/skills/long-task-monitor/SKILL.md` | record GPU model and count and the Matrix restore result; never install into the shared `/verl` or `/swift` environments, ask the user instead |
| IDC services | `.cursor/skills/model-router/SKILL.md` | query capacity first; send no inference request until the user confirms model ID and concurrency; ask before exceeding the ticket's budget or calling paid models |
| IDC storage | — | `/apdcephfs_tj31/...` is mounted only on IDC hosts: any read, write, download, or run that touches a path under it is an IDC ticket; the dispatcher cannot inspect it and relies on the executor's feedback (listings, sizes, hashes) |

A ticket may need several (e.g. downloading a model to IDC storage, serving it
on GPU, then probing it via IDC services); apply every row that applies.

## Dispatcher

1. Commit the code first and record the commit in the ticket. If the code is
   not under git, say so and have the executor record input file hashes.
2. Write a ticket that stands on its own. The executor sees only the ticket,
   the repository, and the shared disk, not this conversation. Fill in every
   template section: exact commands and interpreter, run directory, first-step
   or smoke check, the acceptance milestone, the budget, and what the executor
   may or may not adjust. List the decisions it implements in `- 依据：`.
   Paths under `/apdcephfs_tj31/` exist only on IDC hosts: do not try to create or check them locally; put
   them in an IDC ticket and have the executor report what it finds there.
3. Re-check the number against `ls handoff/tasks/` before committing, then
   tell the user the ticket path so they can start the executor.
4. While a ticket is 进行中, do not modify the code paths it uses. If a change
   is unavoidable, note it in the review section first.
5. To wait on request, run a background watcher instead of polling, for
   example
   `while ! rg -q '^- 状态：(阻塞|待复核)' <ticket>; do sleep 300; done; rg '^- 状态' <ticket>`
   with output monitoring, then end the turn.
6. 阻塞: fix the code or settle the question with the user, append a dated
   re-dispatch note to the spec, and reset to 待领取.
7. 待复核: check the artifacts against the acceptance criteria and append a
   review entry with the results. Close the ticket, or re-dispatch it as in
   step 6.
8. If the project keeps a decision log, follow
   `.cursor/skills/decision-log/SKILL.md`: a review that settles a rule with
   the user becomes a decision entry, referenced from the review as "见 Dxx";
   a decision that makes an open ticket moot cancels or closes it in the same
   change. Results stay in the review, not in the decision.

## Executor

1. Read the ticket, the repository's AGENTS.md, and `handoff/README.md` if
   present. Set 进行中.
2. Record the environment in the first feedback entry: host, interpreter, key
   package versions, and `git rev-parse HEAD` plus whether the worktree is
   clean (or the input hashes when the code is not under git). If HEAD
   differs from the ticket's commit, say so. Add the rows of "Executor
   environments" that apply.
3. Constraints:
   - Do not modify project code. On a code problem, set 阻塞 and paste the
     error and a reproduction command. Local environment problems may be
     handled on your own if recorded.
   - Change only what the spec's constraints allow. Hyperparameters, data,
     model, prompts, and extra experiments are not yours to decide: set 阻塞
     and state the question.
   - Write artifacts only to the run directory named in the ticket. Feedback
     carries summaries and key errors (no more than 20 lines of log); full
     logs stay in the run directory, referenced by path.
   - Never write API keys or other secrets into the ticket, logs, or
     commands; load them with `source .env`.
4. Append feedback at the first-step check and at the end, keeping "script
   finished", "first step passed", and "full run finished" distinct. Set
   待复核 once the acceptance milestone is reached, or 阻塞 if it cannot be
   reached.
