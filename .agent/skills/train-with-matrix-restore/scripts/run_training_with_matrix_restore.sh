#!/usr/bin/env bash
set -Eeuo pipefail

usage() {
  cat <<'EOF'
Usage:
  run_training_with_matrix_restore.sh \
    --train-script PATH \
    --matrix-command COMMAND \
    --run-dir DIR \
    [--matrix-cwd DIR] [--matrix-log FILE] [--train-arg ARG ...] [--warmer-pgid PGID ...] [--skip-gpu-check]
EOF
}

TRAIN_SCRIPT=""
MATRIX_COMMAND=""
RUN_DIR=""
MATRIX_CWD=""
MATRIX_LOG=""
SKIP_GPU_CHECK=0
TRAIN_ARGS=()
WARMER_PGIDS=()

while (($#)); do
  case "$1" in
    --train-script) TRAIN_SCRIPT=${2:?}; shift 2 ;;
    --matrix-command) MATRIX_COMMAND=${2:?}; shift 2 ;;
    --run-dir) RUN_DIR=${2:?}; shift 2 ;;
    --matrix-cwd) MATRIX_CWD=${2:?}; shift 2 ;;
    --matrix-log) MATRIX_LOG=${2:?}; shift 2 ;;
    --train-arg) TRAIN_ARGS+=("${2:?}"); shift 2 ;;
    --warmer-pgid) WARMER_PGIDS+=("${2:?}"); shift 2 ;;
    --skip-gpu-check) SKIP_GPU_CHECK=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done

[[ -n "$TRAIN_SCRIPT" && -n "$MATRIX_COMMAND" && -n "$RUN_DIR" ]] || {
  usage >&2
  exit 2
}
[[ -f "$TRAIN_SCRIPT" ]] || { echo "Training script not found: $TRAIN_SCRIPT" >&2; exit 2; }
command -v nvidia-smi >/dev/null || { echo "nvidia-smi not found" >&2; exit 2; }

mkdir -p "$RUN_DIR"
RUN_DIR=$(cd "$RUN_DIR" && pwd)
TRAIN_LOG="$RUN_DIR/training.log"
MATRIX_LOG=${MATRIX_LOG:-"$RUN_DIR/matrix.log"}
MATRIX_CWD=${MATRIX_CWD:-"$PWD"}
STATUS_FILE="$RUN_DIR/status.env"

gpu_pids() {
  nvidia-smi --query-compute-apps=pid --format=csv,noheader,nounits 2>/dev/null |
    awk 'NF && !seen[$1]++ {print $1}'
}

cmdline() {
  local pid=$1
  tr '\0' ' ' <"/proc/$pid/cmdline" 2>/dev/null || true
}


is_warmer() {
  local pid=$1 arg
  local -a argv=()
  [[ -r "/proc/$pid/cmdline" ]] || return 1
  mapfile -d '' -t argv <"/proc/$pid/cmdline"
  for arg in "${argv[@]:0:2}"; do
    case "${arg##*/}" in
      matrix*.py|matrix*.sh|gpu_warmer_multi.py) return 0 ;;
    esac
  done
  return 1
}
for pgid in "${WARMER_PGIDS[@]}"; do
  [[ "$pgid" =~ ^[0-9]+$ ]] && [[ "$pgid" != "$(ps -o pgid= -p $$ | tr -d ' ')" ]] || exit 3
  mapfile -t members < <(ps -eo pid=,pgid= | awk -v group="$pgid" '$2 == group {print $1}')
  ((${#members[@]})) || { echo "Warmer group $pgid is absent" >&2; exit 3; }
  for pid in "${members[@]}"; do
    is_warmer "$pid" || { echo "Group $pgid contains unrelated PID $pid" >&2; exit 3; }
  done
done
matrix_started=0
restoration_needed=0
start_matrix() {
  ((restoration_needed)) || return 0
  ((matrix_started)) && return 0
  matrix_started=1
  {
    printf 'matrix_start_time=%q\n' "$(date -Is)"
    printf 'training_exit_status=%q\n' "${TRAIN_STATUS:-unknown}"
  } >>"$STATUS_FILE"
  local attempt pid
  for attempt in 1 2; do
    (
      cd "$MATRIX_CWD"
      command=${MATRIX_COMMAND#exec }
      nohup setsid bash -lc "exec $command" >>"$MATRIX_LOG" 2>&1 </dev/null &
      echo "$!" >"$RUN_DIR/matrix.pid"
    )
    pid=$(cat "$RUN_DIR/matrix.pid")
    sleep 3
    if kill -0 "$pid" 2>/dev/null; then
      printf 'matrix_pid=%q\nmatrix_start_status=running\n' "$pid" >>"$STATUS_FILE"
      return 0
    fi
    printf 'matrix_attempt_%s_status=failed\n' "$attempt" >>"$STATUS_FILE"
  done
  printf 'matrix_start_status=failed\n' >>"$STATUS_FILE"
  return 1
}

on_exit() {
  TRAIN_STATUS=$?
  trap - EXIT INT TERM
  printf 'training_end_time=%q\ntraining_exit_status=%q\n' \
    "$(date -Is)" "$TRAIN_STATUS" >>"$STATUS_FILE"
  start_matrix || true
  exit "$TRAIN_STATUS"
}
trap on_exit EXIT INT TERM

printf 'training_start_time=%q\ntrain_script=%q\nmatrix_command=%q\n' \
  "$(date -Is)" "$TRAIN_SCRIPT" "$MATRIX_COMMAND" >"$STATUS_FILE"

for pgid in "${WARMER_PGIDS[@]}"; do
  printf 'Pausing verified warmer process group %s\n' "$pgid"
  restoration_needed=1
  kill -TERM -- "-$pgid"
  for _ in {1..15}; do
    kill -0 -- "-$pgid" 2>/dev/null || break
    sleep 1
  done
  if kill -0 -- "-$pgid" 2>/dev/null; then
    mapfile -t members < <(ps -eo pid=,pgid=,stat= | awk -v group="$pgid" '$2 == group && $3 !~ /^Z/ {print $1}')
    for pid in "${members[@]}"; do is_warmer "$pid" || exit 3; done
    ((${#members[@]} == 0)) || kill -KILL -- "-$pgid"
  fi
done
if ((${#WARMER_PGIDS[@]})); then
  mapfile -t remaining < <(gpu_pids)
  ((${#remaining[@]} == 0)) || { echo "GPU compute remains after warmer pause; refusing training" >&2; exit 3; }
fi

if (( ! SKIP_GPU_CHECK )); then
  mapfile -t occupied < <(gpu_pids)
  if ((${#occupied[@]})); then
    unsafe=0
    for pid in "${occupied[@]}"; do
      cmd=$(cmdline "$pid")
      printf 'GPU PID %s: %s\n' "$pid" "$cmd" >&2
      if ! is_warmer "$pid"; then
        unsafe=1
      fi
    done
    if ((unsafe)); then
      echo "Refusing to stop unresolved or unrelated GPU processes; resolve ownership and authorization first." >&2
      exit 3
    fi
    restoration_needed=1
    for pid in "${occupied[@]}"; do
      pgid=$(ps -o pgid= -p "$pid" 2>/dev/null | tr -d ' ' || true)
      if [[ -n "$pgid" && "$pgid" != "$$" ]]; then
        kill -TERM -- "-$pgid" 2>/dev/null || kill -TERM "$pid" 2>/dev/null || true
      else
        kill -TERM "$pid" 2>/dev/null || true
      fi
    done
    for _ in {1..15}; do
      mapfile -t remaining < <(gpu_pids)
      ((${#remaining[@]} == 0)) && break
      sleep 1
    done
    mapfile -t remaining < <(gpu_pids)
    if ((${#remaining[@]})); then
      for pid in "${remaining[@]}"; do
        cmd=$(cmdline "$pid")
        is_warmer "$pid" || {
          echo "An unrelated or unresolved process appeared while stopping workloads; aborting." >&2
          exit 3
        }
        pgid=$(ps -o pgid= -p "$pid" 2>/dev/null | tr -d ' ' || true)
        [[ -n "$pgid" && "$pgid" != "$$" ]] &&
          kill -KILL -- "-$pgid" 2>/dev/null ||
          kill -KILL "$pid" 2>/dev/null || true
      done
    fi
  fi
fi

restoration_needed=1
set +e
(
  cd "$(dirname "$TRAIN_SCRIPT")"
  bash "$TRAIN_SCRIPT" "${TRAIN_ARGS[@]}"
) 2>&1 | tee "$TRAIN_LOG"
TRAIN_STATUS=${PIPESTATUS[0]}
set -e
exit "$TRAIN_STATUS"
