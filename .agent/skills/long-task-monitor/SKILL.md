---
name: long-task-monitor
description: Monitor long-running jobs such as model training and data generation with minimal token usage. Confirms real progress once, then wakes the agent only on exit, stall, or a low-frequency heartbeat, fixes failures within scope, and notifies the user only when needed. Use after launching any job expected to run for a long time.
---

# Long Task Monitor

## Principles

- Run the job in a durable session (e.g. `tmux`), never as a bare background child.
- Check closely until real progress is confirmed once; switch to the heartbeat
  only after that, and estimate the completion time from the observed rate.
- Measure progress by the task's own counter (training step, valid output
  records), not log growth. It is a stall when the counter has not advanced for
  about 3x the observed interval (at least 30 min), so eval and checkpoint
  saves do not trigger it.
- Wake the agent only on exit, stall, or a heartbeat at the interval below,
  and do not read raw logs while the job is healthy.
  - With event wake-ups (e.g. Cursor): run a background watcher with monitored
    output as in `/loop`, then end the turn. The watcher may poll every few
    minutes; only wake-ups cost tokens.
  - Without them (e.g. Codex): stay in the turn and alternate `clock.sleep` for
    the heartbeat interval with one check that prints a single status line. Do
    not poll a running shell, since every poll is a model round-trip. A crash is
    then noticed up to one heartbeat late.
- If a stall wake turns out to be normal, double the stall threshold instead of
  reusing it.
- A running job is not necessarily healthy: NaN/inf loss, or mostly error or
  empty records in data generation, counts as a failure.
- On failure, diagnose and fix autonomously within scope: code, environment,
  paths, and resource settings that do not change the task's semantics
  (learning rate, epochs, global batch size, max length, data, prompt, and
  model do). Restart into a fresh run directory or archive the old log first so
  the failure evidence survives. Delegating log reading to a subagent is allowed.
- Notify the user only when the job finishes (check the exit status and outputs
  such as the final checkpoint or record count, not just that it ended), when a
  fix is out of scope, or after two failed fixes for the same error.

## GPU slowdown and warmer interference

When GPU work is severely slower than its measured baseline or blocks, inspect
warmer interference early, including during startup before the first optimizer
step. The normal low-frequency stall threshold does not require waiting 30
minutes after an observed severe slowdown.

- Check real progress, per-node GPU compute/memory, process trees, and the active
  warmer controller log. Warmer utilization can hide an idle or blocked task.
- Follow `$train-with-matrix-restore`'s **Warmer interference check** for process
  ownership, a bounded pause/comparison, and restoration. Never kill unresolved
  NVIDIA PIDs or unrelated GPU jobs. A healthy automatic controller stays running
  during normal retries; only a verified diagnostic pause requires restoration.
- Distinguish improvement after yielding from CPU/data/I/O/NCCL or network waits.
  Record evidence before blaming warmer or changing training settings. Report
  missed detection/metrics and any controller intentionally left paused.

## Task types

| Task | Confirm first | Heartbeat | Resume |
|---|---|---|---|
| Training | the first optimizer step works | estimated time of 20 steps, from the step rate after the first step | latest checkpoint |
| Data generation | output records are growing and the first few are valid | about 1/5 of the estimated completion time, at least 30 min | skip completed items |

Callers may add constraints, such as which launcher a restart must use.
