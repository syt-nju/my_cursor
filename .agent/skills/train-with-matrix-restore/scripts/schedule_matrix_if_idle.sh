#!/usr/bin/env bash
set -Eeuo pipefail

usage() {
  cat <<'EOF'
Usage:
  schedule_matrix_if_idle.sh \
    --matrix-command COMMAND \
    --state-dir DIR \
    [--matrix-cwd DIR] [--matrix-log FILE] \
    [--delay-seconds N] [--training-pattern REGEX]
EOF
}

MATRIX_COMMAND=""
STATE_DIR=""
MATRIX_CWD=""
MATRIX_LOG=""
DELAY_SECONDS=600
TRAINING_PATTERN='(^|[[:space:]/])(torchrun|deepspeed)([[:space:]]|$)|torch\.distributed\.run|accelerate[[:space:]]+launch|swift/cli/(sft|pt|rlhf|dpo|grpo|ppo|rm)\.py|(^|[[:space:]])swift[[:space:]]+(sft|pt|rlhf|dpo|grpo|ppo|rm)([[:space:]]|$)|(python|bash)[^[:space:]]*[[:space:]]+[^[:space:]]*(train|finetune|sft)[^[:space:]]*\.(py|sh)'
RUN_CHECK=0

while (($#)); do
  case "$1" in
    --matrix-command) MATRIX_COMMAND=${2:?}; shift 2 ;;
    --state-dir) STATE_DIR=${2:?}; shift 2 ;;
    --matrix-cwd) MATRIX_CWD=${2:?}; shift 2 ;;
    --matrix-log) MATRIX_LOG=${2:?}; shift 2 ;;
    --delay-seconds) DELAY_SECONDS=${2:?}; shift 2 ;;
    --training-pattern) TRAINING_PATTERN=${2:?}; shift 2 ;;
    --run-check) RUN_CHECK=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done

[[ -n "$MATRIX_COMMAND" && -n "$STATE_DIR" ]] || { usage >&2; exit 2; }
[[ "$DELAY_SECONDS" =~ ^[0-9]+$ ]] || { echo "Invalid delay: $DELAY_SECONDS" >&2; exit 2; }
command -v nvidia-smi >/dev/null || { echo "nvidia-smi not found" >&2; exit 2; }

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
SELF="$SCRIPT_DIR/$(basename "$0")"
mkdir -p "$STATE_DIR"
STATE_DIR=$(cd "$STATE_DIR" && pwd)
MATRIX_CWD=${MATRIX_CWD:-$PWD}
MATRIX_LOG=${MATRIX_LOG:-$STATE_DIR/matrix.log}
STATUS_FILE="$STATE_DIR/delayed-matrix-status.env"
SCHEDULER_LOG="$STATE_DIR/delayed-matrix-check.log"
SCHEDULER_PID_FILE="$STATE_DIR/delayed-matrix-check.pid"
MATRIX_PID_FILE="$STATE_DIR/matrix.pid"
LOCK_DIR="$STATE_DIR/delayed-matrix-check.lock"

write_status() {
  local state=$1
  shift
  {
    printf 'state=%q\ntime=%q\n' "$state" "$(date -Is)"
    printf '%s\n' "$@"
  } >"$STATUS_FILE.tmp.$$"
  mv "$STATUS_FILE.tmp.$$" "$STATUS_FILE"
}

is_self_or_related() {
  local target=$1
  local self=${BASHPID:-$$}
  local current=$self
  while [[ "$current" =~ ^[0-9]+$ ]] && ((current > 1)); do
    [[ "$target" == "$current" ]] && return 0
    current=$(ps -o ppid= -p "$current" 2>/dev/null | tr -d ' ' || true)
  done
  current=$target
  while [[ "$current" =~ ^[0-9]+$ ]] && ((current > 1)); do
    [[ "$current" == "$self" ]] && return 0
    current=$(ps -o ppid= -p "$current" 2>/dev/null | tr -d ' ' || true)
  done
  return 1
}

matrix_running() {
  local proc pid command
  for proc in /proc/[0-9]*; do
    pid=${proc##*/}
    [[ ! -r "$proc/cmdline" ]] && continue
    is_self_or_related "$pid" && continue
    command=$(tr '\0' ' ' <"$proc/cmdline" 2>/dev/null || true)
    [[ "$command" == *"$(basename "$SELF")"* ]] && continue
    if [[ "$command" == "$MATRIX_COMMAND" ||
          "$command" =~ (^|[[:space:]/])[Mm][Aa][Tt][Rr][Ii][Xx][^[:space:]/]*([[:space:]]|$) ||
          "$command" =~ gpu[_-]?warmer ||
          "$command" =~ warmer_multi ]]; then
      return 0
    fi
  done
  return 1
}

gpu_pids() {
  nvidia-smi --query-compute-apps=pid --format=csv,noheader,nounits 2>/dev/null |
    awk 'NF && !seen[$1]++ {print $1}'
}

training_pids() {
  local proc pid command
  for proc in /proc/[0-9]*; do
    pid=${proc##*/}
    [[ ! -r "$proc/cmdline" ]] && continue
    is_self_or_related "$pid" && continue
    command=$(tr '\0' ' ' <"$proc/cmdline" 2>/dev/null || true)
    [[ "$command" == *"$(basename "$SELF")"* ]] && continue
    [[ -n "$command" && "$command" =~ $TRAINING_PATTERN ]] && printf '%s\n' "$pid"
  done
}

busy_details() {
  local pids
  pids=$(gpu_pids)
  if [[ -n "$pids" ]]; then
    printf 'gpu_pids=%s' "${pids//$'\n'/,}"
    return 0
  fi
  pids=$(training_pids)
  if [[ -n "$pids" ]]; then
    printf 'training_pids=%s' "${pids//$'\n'/,}"
    return 0
  fi
  return 1
}

run_check() {
  local details attempt pid
  trap 'rmdir "$LOCK_DIR" 2>/dev/null || true' EXIT INT TERM
  sleep "$DELAY_SECONDS"

  if matrix_running; then
    write_status matrix_already_running
    echo "[SKIP] Matrix/warmer is already running."
    return 0
  fi
  if details=$(busy_details); then
    write_status skipped_busy "details=$(printf '%q' "$details")"
    echo "[SKIP] Host is no longer idle: $details"
    return 0
  fi

  for attempt in 1 2; do
    (
      cd "$MATRIX_CWD"
      command=${MATRIX_COMMAND#exec }
      nohup setsid bash -lc "exec $command" >>"$MATRIX_LOG" 2>&1 </dev/null &
      echo "$!" >"$MATRIX_PID_FILE"
    )
    pid=$(cat "$MATRIX_PID_FILE")
    sleep 3
    if kill -0 "$pid" 2>/dev/null; then
      write_status matrix_started "matrix_pid=$pid" "attempt=$attempt"
      echo "[STARTED] Matrix/warmer pid=$pid"
      return 0
    fi
  done

  write_status matrix_start_failed
  echo "[ERROR] Matrix/warmer failed to start after two attempts." >&2
  return 1
}

if ((RUN_CHECK)); then
  run_check
  exit $?
fi

if matrix_running; then
  write_status not_scheduled_matrix_running
  echo "[SKIP] Matrix/warmer is already running."
  exit 0
fi

if [[ -d "$LOCK_DIR" && -f "$SCHEDULER_PID_FILE" ]] &&
   kill -0 "$(cat "$SCHEDULER_PID_FILE")" 2>/dev/null; then
  echo "[SKIP] Delayed Matrix check is already scheduled."
  exit 0
fi

if details=$(busy_details); then
  write_status not_scheduled_busy "details=$(printf '%q' "$details")"
  echo "[SKIP] Host is not idle: $details"
  exit 0
fi

if ! mkdir "$LOCK_DIR" 2>/dev/null; then
  if [[ -f "$SCHEDULER_PID_FILE" ]] && kill -0 "$(cat "$SCHEDULER_PID_FILE")" 2>/dev/null; then
    echo "[SKIP] Delayed Matrix check is already scheduled."
    exit 0
  fi
  rmdir "$LOCK_DIR" 2>/dev/null || true
  mkdir "$LOCK_DIR"
fi

nohup setsid "$SELF" \
  --run-check \
  --matrix-command "$MATRIX_COMMAND" \
  --state-dir "$STATE_DIR" \
  --matrix-cwd "$MATRIX_CWD" \
  --matrix-log "$MATRIX_LOG" \
  --delay-seconds "$DELAY_SECONDS" \
  --training-pattern "$TRAINING_PATTERN" \
  >>"$SCHEDULER_LOG" 2>&1 </dev/null &
scheduler_pid=$!
echo "$scheduler_pid" >"$SCHEDULER_PID_FILE"
write_status scheduled "scheduler_pid=$scheduler_pid" "delay_seconds=$DELAY_SECONDS"
echo "[SCHEDULED] Recheck in ${DELAY_SECONDS}s; scheduler_pid=$scheduler_pid"
