---
name: remote-gpu-training
description: Orchestrate user-confirmed GPU resources across IPs, delegating existing-environment transfer to remote-uv-sync and each host's GPU/Matrix-safe training lifecycle to train-with-matrix-restore. Use for cross-host resource selection, topology, launch ordering, failure gates, and status aggregation; evaluation, W&B, and result recording are out of scope unless explicitly requested.
---

# Remote GPU Training

This skill is the cross-host orchestration layer. Before execution, read and
follow:

- `$remote-uv-sync` for copying and validating an existing environment;
- `$train-with-matrix-restore` for one host's GPU inspection, Matrix pause,
  training wrapper, exit handling, and Matrix restoration.

Do not inline or reimplement either skill's commands or process-handling rules.

## Required inputs

- `NODE_IP_LIST` or an equivalent host list, including advertised GPU counts;
- the training script and required existing environment paths;
- the requested single-node or multi-node topology;
- shared project, model, data, and output paths;
- the native launcher's head-host, rank, port, and startup-order contract.

Ask only for inputs that cannot be established safely from the repository and
the user's request.

## Orchestration workflow

1. Parse the resource list, present the resolved `host[:gpu_count]` pool, and
   obtain confirmation of the hosts available for this run. Do not operate on
   an unconfirmed host.
2. Inspect the training entrypoint to determine which existing environments
   and shared paths each host requires.
3. Invoke `$remote-uv-sync` for every required environment/host pair. Record
   each result and stop before GPU preparation if any selected host fails its
   environment or path validation.
4. Resolve the native training topology. For multi-node training, report the
   head host, node ranks, GPU counts, rendezvous address/port, and startup order.
   Do not introduce a new launcher abstraction. Ask the user when the existing
   launch contract is ambiguous.
5. Invoke `$train-with-matrix-restore` independently on every training host,
   passing that host's training command, rank-specific launcher inputs, GPU
   allocation, durable session/run-state locations, and known Matrix restart
   source. That skill owns all per-host GPU and Matrix decisions.
6. Start hosts in the order required by the native launcher. Retain every
   session name, log path, status path, and host-to-rank mapping.
7. Aggregate host status until the distributed job exits. A run is considered
   started only after the logs establish a positive optimizer step, not model
   loading, dataset mapping, generation-only output, or evaluation at step 0.
8. After exit, collect each host's training status and
   `$train-with-matrix-restore` restoration result. Report any host whose
   wrapper or Matrix restoration did not complete successfully.

## Failure gates

Do not advance when:

- the user has not confirmed the resource pool;
- any selected host fails `$remote-uv-sync`;
- topology, rank mapping, shared paths, or the native launcher contract remain
  ambiguous;
- `$train-with-matrix-restore` is waiting for a per-host GPU ownership decision
  or a Matrix restart command;
- any host fails before rendezvous or reports an early training error.

If one host fails after launch, stop coordinating new launches and follow the
native distributed launcher's shutdown behavior. Per-host cleanup and Matrix
restoration remain owned by `$train-with-matrix-restore`.

## Scope

This skill owns cross-IP selection, dependency ordering, topology, launch
coordination, and status aggregation. It does not own environment-copy
mechanics or per-host GPU/Matrix process handling.

Do not infer or add evaluation, W&B, uploads, result ledgers, or post-training
analysis. The user must request those separately for each run.
