---
name: train-with-matrix-restore
description: Safely run a long GPU training job while pausing and later restoring a Matrix/GPU-warmer workload. Use when asked to inspect GPU occupancy, automatically stop GPU processes whose full command line identifies them as matrix workloads, request confirmation before stopping any other GPU process, launch a training shell script, verify the first optimizer step, and guarantee Matrix restart after training exits.
---

# Train with Matrix Restore

Use `scripts/run_training_with_matrix_restore.sh` for deterministic process handling.

## Workflow

1. Inspect all GPU compute PIDs with `nvidia-smi`.
2. Resolve each PID's full command line and process tree.
3. If every occupying workload clearly contains `matrix` (case-insensitive), stop only those process groups. Record the exact command, working directory, and relevant environment before stopping when it will be used for restoration.
4. If any occupying workload does not clearly contain `matrix`, show its PID, GPU memory, command, and owner. Ask the user before killing it. Do not launch training until the GPUs are free.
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

## Safety rules

- Match `matrix` against the resolved target command, not the current grep/inspection shell.
- Stop process groups gracefully with `TERM`; use `KILL` only after a timeout.
- Never kill a non-Matrix GPU process without explicit user approval.
- Do not claim the first step completed from initialization, dataset mapping, eval step 0, or model loading.
- Preserve existing user changes in the repository.
- Quote all paths and commands.

## Wrapper usage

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
- `--skip-gpu-check`: use only after the GPU decision workflow has already been completed.

The wrapper writes `training.log`, `matrix.log`, `status.env`, and PID files under `--run-dir`.
Pass the Matrix command without a leading `exec`; the wrapper handles process replacement.
