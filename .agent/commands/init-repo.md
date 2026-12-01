---
description: 初始化一个新仓库 —— git、/doc 文档目录、.gitignore、README、AGENTS.md、基于 uv 的本地环境，并完成初始 commit
---

# Init Repo

把当前目录初始化为一个干净、最小化、基于 `uv` 的项目仓库。项目代码通常位于共享盘，但 Python 虚拟环境必须存放在本地磁盘，项目中的 `.venv` 仅作为指向该环境的软连接，避免共享盘 I/O 导致包导入过慢。保持通用，不强加任何脚手架（lint / 测试 / CI 等按需后续再加）。

## 环境类型选择

根据项目依赖的训练框架选择环境：

| 类型 | 环境路径 | 说明 |
| --- | --- | --- |
| verl | `/verl` | 预装 verl 的共享环境，多个项目共用 |
| swift | `/swift` | 预装 ms-swift 的共享环境，多个项目共用 |
| 普通 | `/venvs/<项目名>` | 项目专属环境，由本命令新建 |

判断方式：用户指令或项目已有代码 / 依赖声明中明确使用 verl 或 swift（ms-swift）时，选对应的共享环境；否则使用普通环境。无法明确判断（如两者都出现、只是间接提及）时，停下来询问用户。

```bash
PROJECT_NAME="$(basename "$PWD")"
ENV_TYPE=venvs   # verl | swift | venvs
case "$ENV_TYPE" in
  verl)  VENV_PATH=/verl ;;
  swift) VENV_PATH=/swift ;;
  *)     VENV_PATH="/venvs/$PROJECT_NAME" ;;
esac
```

## 本地虚拟环境硬性规则

- 真实虚拟环境必须位于上表对应路径，不得直接安装在共享盘项目目录中。
- 共享盘项目根目录的 `.venv` 必须是指向 `$VENV_PATH` 的软连接，不得是实体目录；初始化后固定不变，不随运行的框架切换。
- 项目名默认取当前项目根目录名，即 `basename "$PWD"`。
- verl / swift 是只读共享环境，不得以任何方式修改（禁止 `uv sync` / `uv add` / `uv pip install` / `pip install`）；项目 `pyproject.toml` 设置 `[tool.uv] managed = false`，使 uv 拒绝同步、加锁和添加依赖，`uv run` 也只使用 `.venv` 而不改动它。缺少依赖时询问用户，由用户决定是否更新共享环境。
- 项目 README（面向人）与 `AGENTS.md`（面向编码 Agent）都必须明确记录环境位置、软连接结构和依赖管理方式，使后续开发者与 Agent 遵循同一规则。

执行前先确认当前工作目录就是要初始化的项目根目录，且尚未初始化（无 `.git`、无 `pyproject.toml`）。若已存在，停下来向用户确认是覆盖还是跳过对应步骤。

环境检查：

- 项目内 `.venv` 已存在：停下来让用户选择复用、迁移或删除。
- 普通环境：若 `$VENV_PATH` 已存在，停下来让用户选择复用、迁移、改名或删除；不得直接覆盖已有环境。
- verl / swift：`$VENV_PATH/bin/python` 必须已存在，否则停下来告知用户该机器缺少对应环境；不得自行新建或重装。

## 步骤

### 1. 初始化 git

```bash
git init
```

### 2. 创建文档目录

`/doc` 用于存放设计相关文档（架构、关键决策、方案讨论等）。

```bash
mkdir -p doc
```

为避免空目录不被 git 跟踪，放一个占位文件：

```bash
touch doc/.gitkeep
```

### 3. 创建 .gitignore

写入以下内容（软连接 `.cursor` / `.claude` / `.codex` 必须忽略，避免把共享配置提交进项目仓库）：

```gitignore
# Symlinks / shared agent config
.cursor
.claude
.codex

# Python
__pycache__/
*.py[cod]
*.egg-info/
.venv
venv/
env/

# uv
.uv/

# Logs
*.log
logs/

# OS
.DS_Store
```

### 4. 创建或更新 README

项目 README 必须包含环境规则。若 `README.md` 不存在则创建；若已存在则保留原内容并补充对应章节，不得覆盖已有说明。

无论当前使用哪种环境，都完整写入三种环境的约定，并标明当前项目的选择，便于项目后续改用 verl / swift 时直接遵循：

````markdown
## 开发环境

项目代码位于共享盘，但为避免共享盘 I/O 导致 Python 包导入过慢，Python 环境统一放在本地磁盘，项目根目录的 `.venv` 仅是指向它的软连接。

**当前项目使用：`<环境路径>`（<普通 / verl / swift> 环境）**

| 环境类型 | 适用场景 | 环境路径 | 依赖管理 |
| --- | --- | --- | --- |
| verl | 使用 verl 训练 | `/verl`（预装共享环境，多项目共用） | 只读，不安装任何包；缺依赖时联系环境维护者 |
| swift | 使用 ms-swift 训练 | `/swift`（预装共享环境，多项目共用） | 只读，不安装任何包；缺依赖时联系环境维护者 |
| 普通 | 其它情况 | `/venvs/<项目名>`（项目专属） | `uv add <pkg>`、`uv sync` |

- verl / swift 是只读共享环境，项目设置了 `[tool.uv] managed = false`，uv 不会同步或修改它；不要在其中安装、升级或卸载任何包
- 所有环境都不要手动使用 `pip install`
- `.venv` 在初始化时确定后固定不变；某个阶段需要另一个框架时直接调用 `/verl/bin/python` 或 `/swift/bin/python`，不要切换 `.venv`

首次配置（在新机器上）时，确认 `<环境路径>` 存在，并执行：

```bash
ln -s <环境路径> .venv
uv sync   # 仅普通环境；verl / swift 无需同步
```
````

README 中的占位符应替换为当前实际项目名和实际路径，不要原样保留。

### 5. 创建 AGENTS.md

遵循 Codex 的 `AGENTS.md` 规范：文件名固定为 `AGENTS.md`，放在仓库根目录，作用于整个仓库；子目录中的 `AGENTS.md` 可覆盖更具体的规则。内容是写给编码 Agent 的、可直接执行的指令（命令、约束、约定），而不是面向人的介绍；保持简短，项目演进时再补充。若已存在则保留原内容并补充缺失章节。

按以下模板写入，所有占位符替换为实际值；三种环境的约定都要保留，并标明当前项目的选择：

````markdown
# AGENTS.md

## 项目概览

<一句话说明项目目标；初始化时未知则写 TODO>

## 目录结构

- `doc/`：设计文档（架构、关键决策、方案讨论），重要设计变更需同步更新
- `pyproject.toml` / `uv.lock`：依赖声明与锁文件，由 uv 管理，不要手动编辑锁文件（verl / swift 项目为 unmanaged，没有 `uv.lock`）

## 环境要求

当前项目使用：`<环境路径>`（<普通 / verl / swift> 环境）。

通用规则：

- Python 环境位于本地磁盘，项目根目录的 `.venv` 是指向它的软连接；不得在共享盘项目目录中创建实体虚拟环境，不得删除或替换 `.venv` 软连接
- 运行代码统一使用 `uv run <cmd>` 或 `.venv/bin/python`，不要使用系统 Python
- 禁止使用 `pip install`；普通环境的依赖变更必须通过 uv 完成并同时提交 `pyproject.toml` 与 `uv.lock`

初始化时的环境选择规则（仅在初始化时用于决定 `.venv` 指向）：

- 使用 verl：`.venv` -> `/verl`
- 使用 swift（ms-swift）：`.venv` -> `/swift`
- 其它情况：`.venv` -> `/venvs/<项目名>`

`.venv` 初始化后固定不变：Agent 不得修改其指向；更换项目主环境只能由用户决定。某个阶段需要另一个框架时，直接调用对应解释器（如 `/verl/bin/python -m verl.trainer.main_ppo ...`、`/swift/bin/swift sft ...`），不要为此切换 `.venv`，也不得修改该环境。

普通环境（`/venvs/<项目名>`）：

- 安装依赖：`uv add <pkg>`；同步环境：`uv sync`

verl / swift 环境（`/verl`、`/swift`）：

- 预装框架的只读共享环境，多个项目共用；环境不存在时告知用户，不得自行新建或重装
- 不得安装、升级或卸载任何包（禁止 `uv sync` / `uv add` / `uv pip install` / `pip install`）；`pyproject.toml` 中的 `[tool.uv] managed = false` 必须保留，它让 uv 拒绝修改该环境
- 缺少依赖时停下来询问用户，由用户决定是否更新共享环境

## 开发约定

- 改动保持最小、聚焦于当前任务；不要引入任务之外的脚手架
- 提交信息使用 Conventional Commits（`feat:` / `fix:` / `chore:` / `docs:` 等）
- 不要提交 `.venv`、`.cursor`、`.claude`、`.codex` 等软连接或日志文件
````

### 6. 基于 uv 构建环境

用 `uv` 生成最小 `pyproject.toml`（`--bare` 不会生成示例代码 / README / 额外 .gitignore，便于保持最小化）。

普通环境：

```bash
uv init --bare
mkdir -p /venvs
UV_PROJECT_ENVIRONMENT="$VENV_PATH" uv sync
```

verl / swift 环境只读，不做任何同步：让 `requires-python` 与共享环境的 Python 版本一致，并标记为 unmanaged，使 `uv sync` / `uv add` / `uv lock` 直接报错、`uv run` 只使用 `.venv` 而不改动它：

```bash
uv init --bare --python "$VENV_PATH/bin/python"
printf '\n[tool.uv]\nmanaged = false\n' >> pyproject.toml
```

然后在项目根目录创建 `.venv` 软连接：

```bash
ln -s "$VENV_PATH" .venv
```

核验 `.venv` 确实指向对应环境，并确认 Python 可以正常启动（verl / swift 额外确认框架可导入）：

```bash
test "$(readlink -f .venv)" = "$(readlink -f "$VENV_PATH")"
.venv/bin/python -c 'import sys; print(sys.executable)'
.venv/bin/python -c 'import verl'    # 仅 verl
.venv/bin/python -c 'import swift'   # 仅 swift
```

后续依赖管理：普通环境照常使用 `uv sync` 和 `uv add <pkg>`；verl / swift 环境不安装任何包，缺依赖时询问用户。不要手动 `pip install`。

### 7. 初始 commit

确认 `git status` 中 `.cursor` / `.claude` / `.codex` / `.venv` 已被忽略（不应出现在待提交列表里），且 `AGENTS.md` 在待提交列表中，然后：

```bash
git add -A
git commit -m "chore: init repo (uv env, doc dir, gitignore, AGENTS.md)"
```

## 完成后

向用户简要汇报：已初始化的内容、选用的环境类型及判断依据、README 与 AGENTS.md 是否已记录环境规则、`.gitignore` 是否成功忽略软连接、`.venv` 指向的路径，以及 uv 环境是否就绪。
