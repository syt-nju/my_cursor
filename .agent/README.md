# .agent

Shared configuration for Cursor and Claude. Both tools read this directory through symlinks:

- Cursor: `.cursor -> .agent`
- Claude: `.claude -> .agent`

Only the root registration files differ between tools.

## Directory Structure

```text
.agent/
  commands/       # Shared slash commands
  skills/         # Shared skills
  agents/         # Agent persona definitions
  rules/          # Always-on rules
  references/     # Shared reference material
  hooks/          # Shared hook implementations
  hooks.json      # Cursor hook registration
  settings.json   # Claude hook registration
```

## Skills

Skills are loaded on demand from their `SKILL.md` files.

### Research

| Skill | Purpose |
|---|---|
| `deepxiv-cli` | Search, retrieve, and read academic papers |
| `deepxiv-baseline-table` | Build evidence-backed baseline comparison tables |
| `deepxiv-trending-digest` | Summarize recent trending papers |
| `hugging-face-cli` | Operate Hugging Face Hub resources |
| `pdf` | Read and manipulate PDF files |
| `zhihu` | Search and read Zhihu content |

### Software Engineering Lifecycle

| Skill | Purpose |
|---|---|
| `harness-design` | Move from confirmed requirements through lightweight architecture and verification |
| `incremental-implementation` | Implement and verify one coherent slice at a time |

### Model and Training Operations

| Skill | Purpose |
|---|---|
| `kill-gpu` | Clean up explicitly requested local GPU processes |
| `model-router` | Plan and submit concurrent external model requests |
| `remote-gpu-training` | Coordinate training across remote GPU hosts |
| `remote-uv-sync` | Copy and verify uv environments on remote hosts |
| `setup-training-env` | Prepare model training and inference environments |
| `train-with-matrix-restore` | Run Matrix-safe training lifecycles |
| `vllm-bench-serve` | Benchmark OpenAI-compatible model services |
| `wandb-sync` | Track and synchronize offline W&B runs |

### Tooling and Infrastructure

| Skill | Purpose |
|---|---|
| `mcp-tool-acceptance` | Validate proposed MCP tools against production metadata |
| `tencent-proxy` | Enable the outbound proxy after network failures |

### Knowledge

| Skill | Purpose |
|---|---|
| `karpathy-llm-wiki` | Maintain the workspace LLM research wiki |
| `notion-cli` | Read and modify Notion content through the CLI |

### WeCom

| Skill | Purpose |
|---|---|
| `wecomcli-contact` | Search contacts |
| `wecomcli-disk` | Manage files in WeCom Drive |
| `wecomcli-doc` | Manage document content |
| `wecomcli-doc-manage` | Search and administer documents |
| `wecomcli-email` | Send, receive, and manage email |
| `wecomcli-media` | Upload and download media files |
| `wecomcli-message` | Send chat messages and attachments |
| `wecomcli-shared` | Provide shared CLI checks and identity handling |
| `wecomcli-sheet` | Manage traditional online spreadsheets |
| `wecomcli-smartpage` | Create and edit smart pages |
| `wecomcli-smartsheet` | Create and manage smart spreadsheets |
| `wecomcli-todo` | Manage todo items |

### Meta

| Skill | Purpose |
|---|---|
| `clarify-task` | Resolve material ambiguities before implementation |
| `karpathy-guidelines` | Enforce simple, scoped, verifiable changes |
| `skill-creator` | Create or update skills |

## Commands

| Command | Purpose |
|---|---|
| `/clarify-task` | Clarify requirements before planning or implementation |
| `/build` | Implement, test, build, and commit incremental slices |
| `/harness-design` | Run the requirements-to-implementation workflow |
| `/download-paper` | Download a paper |
| `/read-paper` | Read a paper |
| `/select-paper` | Select papers for review |
| `/wiki-digest` | Update the LLM wiki digest |
| `/blog-to-html` | Convert a paper or blog into visual HTML |
| `/publish-reading-list` | Publish a reading list |
| `/publish-visual-reading` | Publish visual reading output |
| `/serve_html` | Preview local HTML over HTTP |
| `/extract_func` | Extract documented functionality |
| `/write-unit-tests` | Add unit tests |
| `/log_bug_fix` | Record a bug fix |
| `/start-subagent` | Start a delegated task |
| `/init-repo` | Initialize a repository |
| `/git-commit` | Create a Git commit |
| `/git-push` | Synchronize with the remote and push |

## Hooks

Hook registration is intentionally empty. Cursor reads `hooks.json`; Claude reads `settings.json`.

## Adding a Skill

1. Create `.agent/skills/<skill-name>/SKILL.md` with YAML frontmatter.
2. Add supporting files only when needed.
3. Optionally add a matching command.
4. Update the skills table above.
