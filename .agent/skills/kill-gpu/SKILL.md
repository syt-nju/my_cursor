---
name: kill-gpu
description: Perform user-requested emergency cleanup of specific GPU processes on the local host when no Matrix training pause/restore lifecycle is involved. Trigger only when the user explicitly asks to free the local GPU; training preparation must use train-with-matrix-restore, and remote cleanup is out of scope.
---

# Emergency Local GPU Cleanup

## Trigger gate

Use this skill only when all of the following are true:

- the user explicitly requests local GPU process cleanup;
- the target is the current host;
- the request is unrelated to starting or preparing a training run;
- no Matrix/GPU-warmer pause or restoration is required.

If the goal is to free GPUs before training, stop and use
`$train-with-matrix-restore`. If cross-IP coordination is involved, use
`$remote-gpu-training`. Do not handle Matrix processes with this skill.

## Procedure

1. Inventory the actual GPU compute PIDs and memory use:

```bash
nvidia-smi --query-compute-apps=pid,used_memory,name --format=csv,noheader
```

2. For every candidate PID, resolve and show its PID, owner, parent/process
   group, and complete untruncated command:

```bash
ps -ww -o pid=,ppid=,pgid=,user=,lstart=,args= -p <PID>
```

Do not select processes merely because their names contain `python` or `vllm`.
Do not treat an inspection command as the target process.

3. Present the exact PID list and proposed signal sequence. Obtain explicit
   confirmation naming each PID or a fully enumerated process group before
   sending any signal. Requests such as "kill all", "clear everything", or
   "free the GPU" identify the goal but are not authorization for an
   unbounded PID set.

4. Send `TERM` only to the confirmed PID or process group:

```bash
kill -TERM <PID>
```

5. Wait for a bounded grace period, then check both process survival and GPU
   occupancy again. Do not send `KILL` before this wait.

6. If a confirmed target survives, show the remaining PID, owner, and complete
   command again. Send `KILL` only when the original exact-PID confirmation
   explicitly covered escalation; otherwise obtain a new explicit confirmation.

```bash
kill -KILL <PID>
```

7. Verify that the confirmed processes exited and report the resulting GPU
   occupancy. Do not claim success from memory totals alone.

## Safety rules

- Never act on an inferred, wildcard, or host-wide PID set.
- Process-group signaling requires listing the affected members before
  confirmation.
- If a reported CUDA PID no longer exists, re-inspect its parent and ownership;
  do not kill a parent process without listing it and receiving explicit
  confirmation.
- Do not use SSH, stop Matrix, launch training, or arrange restoration in this
  skill.
- `KILL` is a last escalation after confirmed `TERM` and a grace period, never
  the first action.

Example verification:

```bash
nvidia-smi --query-compute-apps=pid,used_memory,name --format=csv,noheader
```
