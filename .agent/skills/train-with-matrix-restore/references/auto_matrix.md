# GPU Warmer Automatic Controller (`auto_matrix`)

`scripts/auto_matrix.sh` directly samples utilization across the selected GPUs without depending on model names, serving frameworks, ports, or HTTP metrics endpoints.

```bash
bash scripts/auto_matrix.sh --check
WARMER_PYTHON=/path/to/torch-env/bin/python bash scripts/auto_matrix.sh
```

## Behavior

- **Training protection**: When an `ms-swift` / `verl` training entry point or training Ray worker is detected, the controller immediately stops its warmer so data loading, initialization, and checkpoint saves are never contended. If an unmanaged external warmer is already running, no duplicate instance is started.
- **Idle-to-warm gate**: When no training is detected, `nvidia-smi` samples all selected GPUs. The maximum utilization must stay strictly below `GPU_THRESHOLD` (default `1%`) for at least `IDLE_SECONDS` (default `300s`) **and** at least `IDLE_SAMPLES` (default `30`) consecutive low-utilization samples before starting the warmer. Any busy GPU blocks the whole group.
- **Live probing while warming**: While the warmer is active, the controller probes real load every `PROBE_INTERVAL` seconds by sending `SIGSTOP` only to its own warmer process group, waiting `SAMPLE_SECONDS` (at least `2s`) for in-flight kernels and the NVIDIA utilization window to drain, sampling all GPUs, and resuming with `SIGCONT`. If real load exceeds `GPU_THRESHOLD` or sampling fails, it stops the warmer process group (releasing GPU memory) and resets the idle timer/sample counter.
- **Tuning example for higher average duty cycle**: Setting `WARMER_BUSY_MS=100`, `WARMER_IDLE_MS=0`, `PROBE_INTERVAL=18`, `SAMPLE_SECONDS=2` runs roughly 18s active + 2s probe pause per cycle.

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `CHECK_INTERVAL` | `2` | Process inspection interval (seconds) |
| `PROBE_INTERVAL` | `3` | Utilization probe interval while warming (seconds) |
| `SAMPLE_SECONDS` | `2` | Drain wait after `SIGSTOP` before sampling (minimum `2`) |
| `IDLE_SECONDS` | `300` | Continuous idle duration required before starting warmer |
| `IDLE_SAMPLES` | `30` | Consecutive low-utilization samples required before starting |
| `GPU_THRESHOLD` | `1` | Max GPU utilization (%) allowed to treat host as idle |
| `WARMER_GPUS` | `0,1,2,3,4,5,6,7` | Comma-separated physical GPU indices |
| `WARMER_PYTHON` | `python3` | Python interpreter with PyTorch installed |
| `WARMER_MEM_GB` | `1` | Target memory footprint per GPU (GiB) |
| `WARMER_BUSY_MS` | `75` | Matrix-multiply busy duration per cycle (ms) |
| `WARMER_IDLE_MS` | `25` | Sleep duration per cycle (ms) |
| `WARMER_N` | `4096` | Matrix dimension |
| `CONTROLLER_PYTHON` | `python3` | Controller interpreter (stdlib only, no PyTorch required) |

## Locks & Testing

- Single controller per host via `/tmp/auto_matrix.lock`. On exit, it cleans up only its own warmer process group and never touches training or serving processes.
- Training detection relies on local PID namespace visibility; custom training entry points should be verified before relying on automatic yielding.

```bash
bash -n scripts/auto_matrix.sh
python3 -m unittest discover -s scripts -p 'test_auto_matrix.py' -v
```
