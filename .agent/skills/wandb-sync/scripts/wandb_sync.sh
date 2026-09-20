#!/usr/bin/env bash
# 后台常驻运行 wandb_sync.py，按项目名或全局模式区分实例。
# 不额外记 pid：wandb_sync.py 已把自己的 pid 写进 flock 锁文件，直接读它。
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

# 凭证不放在 skill 目录里，默认去脚本仓库取，可用 WANDB_ENV_FILE 覆盖
ENV_FILE="${WANDB_ENV_FILE:-/apdcephfs_tj5/share_303697531/yutengshen/script/.env.local}"

load_env() {
    if [ -n "${WANDB_API_KEY:-}" ]; then
        return 0
    fi
    if [ ! -f "${ENV_FILE}" ]; then
        echo "缺少凭证文件 ${ENV_FILE}" >&2
        echo "用 WANDB_ENV_FILE=/path/to/.env.local 指定，或参考 SKILL.md 创建" >&2
        exit 1
    fi
    # shellcheck source=/dev/null
    . "${ENV_FILE}"
}

usage() {
    cat <<'EOF'
用法: wandb_sync.sh {start|stop|status|log} [--all | 项目名...]

  start   - 后台常驻同步（默认项目: opd distill）
  stop    - 停止该组项目的同步
  status  - 查看是否在跑
  log     - 看最近日志（-f 可跟随）

  --all   - 动态扫描整个 WANDB_BASE，全局追踪最新 N 个 run

可选环境变量:
  WANDB_LATEST=3     每个项目追踪最新几个 run
  WANDB_WORKERS=6    并发同步线程数
  WANDB_INTERVAL=60  每轮重新扫描的间隔（秒）
  WANDB_BASE=...     wandb 根目录
  WANDB_ENV_FILE=... 凭证文件路径（默认脚本仓库的 .env.local）
  WANDB_LOG_DIR=...  日志目录（默认脚本仓库的 logs/）

例:
  ./wandb_sync.sh start opd distill
  WANDB_LATEST=5 ./wandb_sync.sh start my_project
  WANDB_LATEST=5 ./wandb_sync.sh start --all
  ./wandb_sync.sh status opd distill
  ./wandb_sync.sh log opd distill
EOF
    exit 1
}

ACTION="${1:-}"
[ -z "${ACTION}" ] && usage
shift

# -f 可出现在任意位置，其余参数都当项目名
FOLLOW=0
ALL_PROJECTS=0
PROJECTS=()
for arg in "$@"; do
    if [ "${arg}" = "-f" ]; then
        FOLLOW=1
    elif [ "${arg}" = "--all" ]; then
        ALL_PROJECTS=1
    else
        PROJECTS+=("${arg}")
    fi
done
if [ "${ALL_PROJECTS}" -eq 1 ] && [ ${#PROJECTS[@]} -ne 0 ]; then
    echo "--all 不能与项目名同时使用" >&2
    exit 1
fi
[ "${ALL_PROJECTS}" -eq 0 ] && [ ${#PROJECTS[@]} -eq 0 ] && PROJECTS=(opd distill)

# 排序后再拼名字，这样传参顺序不影响命中哪个实例。
# LC_ALL=C 用字节序，与 wandb_sync.py 里 sorted() 的默认锁名对齐。
if [ "${ALL_PROJECTS}" -eq 1 ]; then
    SLUG="all"
    DISPLAY_PROJECTS="全部项目（全局最新）"
else
    SLUG="$(printf '%s\n' "${PROJECTS[@]}" | LC_ALL=C sort | paste -sd- -)"
    DISPLAY_PROJECTS="${PROJECTS[*]}"
fi
# 日志不写进 skill 目录，默认落在脚本仓库的 logs/ 下
LOG_DIR="${WANDB_LOG_DIR:-/apdcephfs_tj5/share_303697531/yutengshen/script/logs}"
LOG_FILE="${LOG_DIR}/wandb_sync_${SLUG}.log"
LOCK_FILE="/tmp/wandb_sync_${SLUG}.lock"

running_pid() {
    [ -f "${LOCK_FILE}" ] || return 1
    # 锁仍被持有说明进程活着；能拿到锁就说明它已经退了
    flock -n "${LOCK_FILE}" true 2>/dev/null && return 1
    local pid
    pid="$(cat "${LOCK_FILE}" 2>/dev/null)"
    [ -n "${pid}" ] && echo "${pid}"
}

case "${ACTION}" in
    start)
        if pid="$(running_pid)"; then
            echo "已在运行（项目: ${DISPLAY_PROJECTS}），PID ${pid}"
            exit 0
        fi
        mkdir -p "$(dirname -- "${LOG_FILE}")"
        load_env
        MODE_ARGS=(--projects "${PROJECTS[@]}")
        [ "${ALL_PROJECTS}" -eq 1 ] && MODE_ARGS=(--all-projects)
        setsid nohup python3 "${SCRIPT_DIR}/wandb_sync.py" \
            "${MODE_ARGS[@]}" \
            --latest "${WANDB_LATEST:-3}" \
            --workers "${WANDB_WORKERS:-6}" \
            --interval "${WANDB_INTERVAL:-60}" \
            ${WANDB_BASE:+--base "${WANDB_BASE}"} \
            >>"${LOG_FILE}" 2>&1 &
        sleep 3
        if pid="$(running_pid)"; then
            echo "已启动（项目: ${DISPLAY_PROJECTS}），PID ${pid}"
            echo "日志: ${LOG_FILE}"
        else
            echo "启动失败，见 ${LOG_FILE}" >&2
            tail -n 20 "${LOG_FILE}" 2>/dev/null
            exit 1
        fi
        ;;
    stop)
        if pid="$(running_pid)"; then
            kill "${pid}"
            for _ in $(seq 10); do
                running_pid >/dev/null || break
                sleep 1
            done
            if running_pid >/dev/null; then
                kill -9 "${pid}" 2>/dev/null || true
            fi
            echo "已停止（项目: ${DISPLAY_PROJECTS}），PID ${pid}"
        else
            echo "未在运行（项目: ${DISPLAY_PROJECTS}）"
        fi
        ;;
    status)
        if pid="$(running_pid)"; then
            echo "运行中（项目: ${DISPLAY_PROJECTS}），PID ${pid}"
            tail -n 5 "${LOG_FILE}" 2>/dev/null
        else
            echo "未运行（项目: ${DISPLAY_PROJECTS}）"
        fi
        ;;
    log)
        if [ ! -f "${LOG_FILE}" ]; then
            echo "暂无日志: ${LOG_FILE}"
            exit 0
        fi
        if [ "${FOLLOW}" -eq 1 ]; then
            tail -f "${LOG_FILE}"
        else
            tail -n 40 "${LOG_FILE}"
        fi
        ;;
    *)
        usage
        ;;
esac
