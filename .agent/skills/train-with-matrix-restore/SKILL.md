---
name: train-with-matrix-restore
description: "Run training on one host with an automatic GPU warmer controller, verify that it yields to training, and diagnose warmer interference when GPU work slows or blocks. Bundles auto_matrix controller/warmer scripts and supports legacy pause/restore."
---

# Train with Matrix Restore

Choose the warmer mode from the actual process tree. Keep an existing automatic
controller running during normal training; use
`scripts/run_training_with_matrix_restore.sh` only for legacy pause/restore.

## Bundled scripts & references

- `scripts/auto_matrix.sh` / `scripts/auto_matrix.py` — automatic GPU utilization monitor and warmer controller
- `scripts/matrix_gpu_warmer.py` — multi-GPU warmer worker invoked by `auto_matrix.py`
- `scripts/test_auto_matrix.py` — unit tests for `auto_matrix.py`
- `scripts/run_training_with_matrix_restore.sh` — legacy pause/restore training wrapper
- `scripts/schedule_matrix_if_idle.sh` — legacy delayed idle recovery helper
- `references/auto_matrix.md` — environment variables, lock file, and probe tuning reference

## Execution boundary

This skill owns one host's GPU decision, automatic-controller verification,
legacy pause/restore data, durable training launch, first-step verification,
and exit status.

Do not copy environments here; use `$remote-uv-sync` for existing-environment transfer.

## Automatic controller (preferred)

1. Inspect GPU compute, training, and warmer processes on the actual host.
   Identify `auto_matrix.py` and its worker process group from the process tree;
   `gpu_warmer_multi.py` alone does not establish whether a controller owns it.
2. Keep the existing controller/session running. Do not routinely stop or restart
   it before training, after training, or on a training retry. Do not pass its
   workers to `--warmer-pgid`, wrap it as `--matrix-command`, or schedule another
   warmer with the legacy recovery helper.
3. Launch the authorized training in its normal durable session. Confirm the
   controller recognizes its training CLI or local Ray worker and releases the
   warmer GPU compute/memory. Normal detection is asynchronous: the default
   check interval is 2 seconds plus inspection time, not a guaranteed deadline.
   If warmer compute persists, inspect its log and follow the interference check
   below before continuing a competing workload. Do not bypass checks with
   `--skip-gpu-check` just to force the legacy wrapper to run.
4. Verify the first optimizer step and monitor with `$long-task-monitor`.
   The automatic mode does not require a Matrix restart command or exit trap.
5. After exit, verify the controller remains alive. With no training or service
   requests and GPU utilization below its threshold, it resumes automatically
   after the configured idle delay (default 60 seconds) plus CUDA initialization.
   Low utilization alone is insufficient when a recognized training process
   remains alive. Diagnose unexpected inactivity rather than starting a second
   warmer. Restore a missing controller once from its captured launch configuration.

The automatic controller entrypoint is bundled at `scripts/auto_matrix.sh`
(calling `scripts/auto_matrix.py` and `scripts/matrix_gpu_warmer.py`). Inspect
any live controller session and its active launch script/environment to verify
its running configuration. Consult `references/auto_matrix.md` when configuring
or tuning it. Use the task's authorized host list, not an old deployment list.

The controller protects recognized ms-swift/verl training and probes real GPU
utilization via `nvidia-smi` (briefly pausing only its own warmer process group
during sampling). Training-only rollout nodes and PID namespace visibility
still require runtime verification; do not infer protection from GPU
utilization or `vllm`/`fsdp`/`accelerate` keywords alone.

## Warmer interference check

When training, inference, or evaluation becomes severely slower than its own
baseline, or progress blocks, check warmer interference early; do not assume
that an alive automatic controller has yielded correctly.

1. Compare real progress counters/step times, GPU compute/memory, the training or
   service process tree, and controller logs on every participating node. High
   GPU utilization may be warmer compute and is not proof of useful progress.
   Resolve NVIDIA PIDs through the actual PID namespace; never signal unresolved
   PID numbers. Check for duplicate/legacy warmers and missed training workers.
2. Look for concurrent warmer compute, absent training-detection events, metric
   failures, or wrongly configured service endpoints. Separate CPU/data/I/O/NCCL
   waits and model-version network checks from GPU contention.
3. If warmer interference is plausible, capture the controller's exact launch
   configuration, environment, log, and working directory privately. Briefly
   pause only the verified warmer/controller workload within existing task
   authorization and compare progress over a representative interval. Stop the
   controller gracefully so its owned workers are cleaned up; stopping a worker
   alone can cause automatic respawn. For a legacy warmer, use legacy pause/restore.
   Do not stop unrelated training or services.
4. Record whether progress improves. If it does, fix the specific detection or
   metrics issue and verify protection before restoring the controller once.
   If it does not, restore the controller and continue other diagnosis. If a
   detection fix is outside scope, report the cause and explicitly record any
   controller left paused; do not silently leave the host unmanaged or recreate
   a competing warmer. This is an exceptional diagnostic pause, not a per-run step.

## Legacy pause/restore workflow

1. Inspect all GPU compute PIDs with `nvidia-smi`.
2. Resolve each PID's owner, full command line, process group, working
   directory, and process tree.
3. Clearly identified Matrix / GPU warmer workloads may be paused without asking again. This includes `matrix_gpu_warmer.py` and `gpu_warmer_multi.py`; the latter need not contain `matrix` in its command. Verify the actual executable/script and process tree, record the exact command, working directory, and relevant environment, and restore the captured workload after training exits, including failure or interruption.
4. For any other GPU workload, obtain explicit approval for its exact PID or process group before stopping it. Existing session authorization remains valid. Resource authorization does not authorize stopping unrelated training or services.
   If NVIDIA reports a PID absent from `/proc`, inspect the target node over SSH, its PID namespace, process tree, and NVIDIA device descriptors. Never signal unresolved NVIDIA PID numbers. After resolving a known warmer's actual process group, use `--warmer-pgid PGID`; the wrapper validates the script, arms restoration before pausing, and refuses training if any GPU compute process remains afterward.
5. Select the Matrix restart behavior:
   - Prefer a user-provided restart command.
   - Otherwise, when an active Matrix process was captured, replay its recorded launch command.
   - Otherwise use the configured known launcher.
   - Never invent a launcher when none is known; require one.
6. Launch the wrapper in a persistent `tmux` session or equivalent durable supervisor. Do not use a bare background child that can die when the agent shell exits.
7. Tail the training log until the first actual training optimizer step is present. An `eval_on_start` result is step 0 and does not satisfy this check. Accept structured trainer output containing a positive `global_step`, `step`, or the first positive training-loss record.
8. Check for early failures: traceback, CUDA OOM, NCCL error, missing files, or exited launcher. Report the log path and PID/session.
9. Keep the wrapper running until training exits. Its `EXIT`, `INT`, and `TERM` trap must start Matrix whether training succeeds or fails.
10. After exit, verify both the training status and Matrix GPU occupancy. If Matrix restart fails, retry once and report the failure explicitly.
11. During post-run reconciliation or a later status check, if the host has no
    Matrix/warmer process, no GPU compute process, and no training launcher or
    worker process, schedule a one-shot cron-equivalent check for 10 minutes later with
    `scripts/schedule_matrix_if_idle.sh`. The delayed check must start Matrix
    only if the host is still idle. If Matrix or another workload appears in
    the meantime, it must exit without changing that workload.

## Monitoring

Follow `$long-task-monitor`. Training retries keep the automatic controller
running; only legacy warmers require the pause/restore wrapper.

## Safety rules

- Identify Matrix / warmer from the actual executable or script and resolved process tree, never from inspection shells or arbitrary command arguments.
- Stop process groups gracefully with `TERM`; use `KILL` only after a timeout.
- Identified Matrix / GPU warmers may be paused without repeated confirmation; all other GPU workloads require explicit authorization. Restore captured legacy warmers on exit; preserve automatic controllers normally.
- Training-time GPU release must stay in this Matrix-aware lifecycle; do not
  hand it off to `$kill-gpu`.
- A delayed idle recovery requires an exact, previously captured or
  user-provided Matrix command. Never invent a launcher. Treat any GPU compute
  process as busy, and also check for launchers such as torchrun, DeepSpeed,
  Accelerate, or Swift training before scheduling and again before starting.
- Delayed recovery must be idempotent: do not stack multiple pending checks for
  the same state directory, and do not start a second Matrix process when one
  is already running.
- Do not claim the first step completed from initialization, dataset mapping, eval step 0, or model loading.
- Preserve existing user changes in the repository.
- Quote all paths and commands.

## Legacy wrapper usage

```bash
bash scripts/run_training_with_matrix_restore.sh \
  --train-script /absolute/path/to/train.sh \
  --matrix-command "python3 /absolute/path/matrix.py --matrix-size 2048 --duration 30000000 --batch-size 2" \
  --run-dir /absolute/path/to/run-state
```

Optional flags:

- `--train-arg ARG`: append one argument to the training script; repeat as needed.
- `--matrix-cwd DIR`: working directory for Matrix.
- `--matrix-log FILE`: Matrix log destination.
- `--warmer-pgid PGID`: pause a verified Matrix / GPU warmer process group using actual namespace PIDs; repeat for multiple groups. Restoration is armed before pausing.
- `--skip-gpu-check`: use only after the GPU decision workflow has already been completed.

The wrapper writes `training.log`, `matrix.log`, `status.env`, and PID files under `--run-dir`.
Pass the Matrix command without a leading `exec`; the wrapper handles process replacement.

## Legacy delayed idle recovery

Use this helper only when no automatic controller is running or being restored
and an inspection finds an unexpectedly idle host after training or cleanup:

```bash
bash scripts/schedule_matrix_if_idle.sh \
  --matrix-command "python3 /absolute/path/matrix.py --matrix-size 2048" \
  --matrix-cwd /absolute/path \
  --state-dir /absolute/path/to/recovery-state
```

The default delay is 600 seconds. The scheduler immediately declines when
Matrix, a GPU process, or a recognized training process exists. Otherwise it
runs detached, repeats the same checks after the delay, and starts the exact
Matrix command only if the host remains idle. Inspect
`delayed-matrix-status.env` and `delayed-matrix-check.log` in the state
directory for the result. Use `--training-pattern REGEX` when the active
project has a non-standard launcher name that the default detector would not
recognize.
