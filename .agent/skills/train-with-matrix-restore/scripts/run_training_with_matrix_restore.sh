#!/usr/bin/env bash
set -Eeuo pipefail

usage() {
  cat <<'EOF'
Usage:
  run_training_with_matrix_restore.sh \
    --train-script PATH \
    --matrix-command COMMAND \
    --run-dir DIR \
    [--matrix-cwd DIR] [--matrix-log FILE] [--train-arg ARG ...] [--skip-gpu-check]
EOF
}

TRAIN_SCRIPT=""
MATRIX_COMMAND=""
RUN_DIR=""
MATRIX_CWD=""
MATRIX_LOG=""
SKIP_GPU_CHECK=0
TRAIN_ARGS=()

while (($#)); do
  case "$1" in
    --train-script) TRAIN_SCRIPT=${2:?}; shift 2 ;;
    --matrix-command) MATRIX_COMMAND=${2:?}; shift 2 ;;
    --run-dir) RUN_DIR=${2:?}; shift 2 ;;
    --matrix-cwd) MATRIX_CWD=${2:?}; shift 2 ;;
    --matrix-log) MATRIX_LOG=${2:?}; shift 2 ;;
    --train-arg) TRAIN_ARGS+=("${2:?}"); shift 2 ;;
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

if (( ! SKIP_GPU_CHECK )); then
  mapfile -t occupied < <(gpu_pids)
  if ((${#occupied[@]})); then
    unsafe=0
    for pid in "${occupied[@]}"; do
      cmd=$(cmdline "$pid")
      printf 'GPU PID %s: %s\n' "$pid" "$cmd" >&2
      if [[ ! "$cmd" =~ [Mm][Aa][Tt][Rr][Ii][Xx] ]]; then
        unsafe=1
      fi
    done
    if ((unsafe)); then
      echo "Refusing to stop non-Matrix GPU processes; obtain explicit user approval first." >&2
      exit 3
    fi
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
        [[ "$cmd" =~ [Mm][Aa][Tt][Rr][Ii][Xx] ]] || {
          echo "A non-Matrix process appeared while stopping workloads; aborting." >&2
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

matrix_started=0
start_matrix() {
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

set +e
(
  cd "$(dirname "$TRAIN_SCRIPT")"
  bash "$TRAIN_SCRIPT" "${TRAIN_ARGS[@]}"
) 2>&1 | tee "$TRAIN_LOG"
TRAIN_STATUS=${PIPESTATUS[0]}
set -e
exit "$TRAIN_STATUS"
