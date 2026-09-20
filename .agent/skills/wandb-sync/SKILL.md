---
name: wandb-sync
description: 追踪并持续同步 wandb offline run 到云端。当用户要求启动/停止/查看 wandb 同步、某个项目的 wandb 曲线没更新、offline run 需要上传，或问"同步在跑吗"时使用。
---

# wandb 离线 run 同步

常驻进程按固定间隔扫描指定项目下最新的 N 个 offline run 并 `wandb sync`；
也可扫描整个 wandb 根目录，全局只追踪最新 N 个。新开的 run 会在下一轮自动纳入，
不需要重启。

脚本随本 skill 分发，在 `scripts/` 下，无需依赖外部仓库：

- `scripts/wandb_sync.sh` — 唯一入口（start/stop/status/log）
- `scripts/wandb_sync.py` — 同步引擎，多线程，flock 单实例保护

凭证和日志**不放在 skill 目录**，默认取自脚本仓库
`/apdcephfs_tj5/share_303697531/yutengshen/script`，可用 `WANDB_ENV_FILE`
和 `WANDB_LOG_DIR` 覆盖。

若报「缺少凭证文件」，在凭证目录建好文件并填入 wandb key：

```bash
cp .env.local.example .env.local && chmod 600 .env.local
```

## 常用操作

从 skill 目录调用（下方 `$SKILL` 指本 skill 所在目录）：

```bash
cd "$SKILL/scripts"

./wandb_sync.sh start opd distill    # 启动（不带项目名则默认 opd distill）
WANDB_LATEST=5 ./wandb_sync.sh start --all  # 整个根目录全局最新 5 个
./wandb_sync.sh status opd distill   # 是否在跑 + 最近 5 行日志
./wandb_sync.sh log opd distill      # 最近 40 行；带 -f 跟随输出
./wandb_sync.sh stop opd distill     # 停止
```

项目名是实例标识，**四个子命令要传同一组项目名**才能命中同一个实例。
顺序不影响（`opd distill` 与 `distill opd` 等价，内部按排序归一）。
`-f` 放在哪个位置都识别。

全局模式的四个子命令都传 `--all`。它会动态发现 `$WANDB_BASE/*/wandb/`
下的项目，并在所有项目之间只选最新 N 个 run；实例名固定为 `all`。

## 调参

通过环境变量覆盖，只在 `start` 时生效：

| 变量 | 默认 | 含义 |
|---|---|---|
| `WANDB_LATEST` | 3 | 普通模式为每项目数量；`--all` 为全局总数 |
| `WANDB_WORKERS` | 6 | 并发同步线程数 |
| `WANDB_INTERVAL` | 60 | 每轮重新扫描间隔（秒） |
| `WANDB_BASE` | `.../yutengshen/wandb` | wandb 根目录 |
| `WANDB_ENV_FILE` | 脚本仓库的 `.env.local` | 凭证文件路径 |
| `WANDB_LOG_DIR` | 脚本仓库的 `logs/` | 日志目录 |

`WANDB_ENV_FILE` 和 `WANDB_LOG_DIR` 在四个子命令上都要一致传：
前者只 `start` 用得到，后者决定 `log`/`status` 去哪读日志。

```bash
WANDB_LATEST=5 WANDB_INTERVAL=30 ./wandb_sync.sh start my_project
```

## 排查

先 `status`，再按现象走：

**说未运行，但你以为它在跑** — 通常是进程已退出。看 `log` 尾部；
`WANDB_API_KEY is not set` 说明凭证文件缺失或没被 source。
另一种可能是锁文件被误删：那会让进程失去管理入口变成孤儿，
`status` 显示未运行但 `ps -ef | grep wandb_sync.py` 还能看到它，需手动 kill。

**在跑但曲线不更新** — 看日志里 `found 0/3 run(s)`。为 0 说明路径下没扫到
run，检查项目名拼写和 `WANDB_BASE`，实际目录应为
`$WANDB_BASE/<project>/wandb/` 下的 `offline-run-*` 或 `run-*`。

**提示 another tracker already holds ...** — 同组项目已有实例在跑。
`status` 会给出 PID；确认要换参数重启就先 `stop`。

**同步报网络错误** — 需要走公司代理，代理设置在 `.env.local` 里（`http_proxy`
等）。若外网确实不通，参考 `tencent-proxy` skill。

## 注意

- 实例名 = 项目名排序后用 `-` 连接。锁在 `/tmp/wandb_sync_<实例名>.lock`，
  日志在 `$WANDB_LOG_DIR/wandb_sync_<实例名>.log`。
- 不要手动删 `/tmp` 下的锁文件，那是 `stop`/`status` 找进程的唯一凭据。
- 单实例由该锁的 flock 保证，锁里存的就是进程 pid，`stop`/`status` 直接读它，
  没有额外 pid 文件；进程被 kill -9 后锁自动释放，不会留下假状态。
- 本机没有 tmux/screen，启动走 `setsid nohup`，断开 ssh 不会带走进程。
- 引擎同步时带 `--include-synced --no-mark-synced`，所以同一个 run 会被反复
  推送以获取增量，这是预期行为，不是重复上传的 bug。
- 不要为"换一组项目"去改脚本，直接把项目名当参数传，多组可并行常驻。
