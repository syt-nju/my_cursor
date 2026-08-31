---
name: remote-uv-sync
description: Copy one or more existing uv virtual environments to a remote Linux host over SSH with rsync, then verify interpreter compatibility, imports, CUDA visibility, and path aliases. Use when GPU jobs run on another host but project data is on shared storage.
---

# Remote uv Sync

## Workflow

1. Confirm passwordless SSH and identify the remote username, host, and target paths.
2. Check both hosts use the same Python minor version and compatible architecture:

```bash
LOCAL_ENV/bin/python -V
ssh HOST 'python3 -V; uname -m'
```

3. Ensure `rsync` exists remotely. Install it only when package-manager access is available.
4. Create the target directory, then copy the environment contents rather than the directory name:

```bash
ssh HOST 'mkdir -p /target/env'
rsync -aH --info=stats2 /local/env/ HOST:/target/env/
```

Do not use `--delete` unless the user explicitly requests an exact mirror.

5. Preserve absolute interpreter paths. A copied uv environment may contain links such as
`bin/python -> /usr/bin/python3.12`; verify that target exists remotely.
6. If shared storage has a host-specific mount prefix, create only a confirmed alias or update
the invoking scripts. Never assume two mount paths are equivalent without checking the same file.
7. Validate the copied environment on the remote host:

```bash
ssh HOST '/target/env/bin/python - <<'"'"'PY'"'"'
import sys
print(sys.version)
PY'
```

For GPU environments, also import the required packages and check CUDA:

```bash
ssh HOST '/target/env/bin/python - <<'"'"'PY'"'"'
import torch
print(torch.__version__, torch.cuda.is_available(), torch.cuda.device_count())
PY'
```

8. Run the application's smallest non-destructive config or import smoke test from its repository
root. Editable/local packages may require `PYTHONPATH=$REPO_ROOT`.
9. Record any remote-only compatibility fixes. Do not sync remote mutations back into the source
environment unless requested.

## Operational rules

- Quote all paths.
- Use trailing slashes on source environments (`/env/`) to copy contents into the target.
- Use `tmux` for long-running remote commands.
- Inspect remote GPU processes before any GPU smoke test; never kill unrelated work.
- A successful rsync is not sufficient: interpreter, key imports, and the real CLI/module entry
point must all run remotely.
