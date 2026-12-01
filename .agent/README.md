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
| `hugging-face-cli` | Operate Hugging Face Hub resources |
| `pdf` | Read and manipulate PDF files |
| `zhihu` | Search and read Zhihu content |

### Software Engineering Lifecycle

| Skill | Purpose |
|---|---|
| `decision-log` | Keep a numbered, supersede-only decision log |
| `experiment-comparison` | Enforce task-scoped experiment comparison protocols |
| `harness-design` | Move from confirmed requirements through lightweight architecture and verification |
| `incremental-implementation` | Implement and verify one coherent slice at a time |

### Model and Training Operations

| Skill | Purpose |
|---|---|
| `kill-gpu` | Clean up explicitly requested local GPU processes |
| `long-task-monitor` | Monitor long-running jobs with low-frequency wake-ups |
| `remote-uv-sync` | Copy and verify uv environments on remote hosts |
| `setup-training-env` | Prepare model training and inference environments |
| `train-with-matrix-restore` | Run GPU-warmer-safe training lifecycles with bundled `auto_matrix` controller |
| `vllm-bench-serve` | Benchmark OpenAI-compatible model services |

### Knowledge

| Skill | Purpose |
|---|---|
| `notion-cli` | Read and modify Notion content through the CLI |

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
