---
name: notion-cli
description: >-
  Uses the Notion CLI (`ntn`) to read and modify Notion pages, query data
  sources, upload files, call the Notion API, and manage Notion Workers. Use
  when the user mentions Notion, `ntn`, Notion pages or databases, file
  uploads to Notion, or Notion Workers.
---

# Notion CLI

Use `ntn` as the execution layer. Verify live command help before constructing
non-trivial requests; the CLI and API evolve.

## Preflight

1. Run `command -v ntn` and `ntn --version`.
2. If missing, follow the official installation guide:
   - macOS/Linux: `curl -fsSL https://ntn.dev | bash`
   - npm fallback: Node.js 22+ and `npm install --global ntn`
3. Check authentication without exposing credentials:
   - If `NOTION_API_TOKEN` is set, use it and never print its value.
   - Otherwise run `ntn doctor`.
   - If login is required, ask the user to complete `ntn login`; use
     `ntn login --no-browser` on remote hosts.

Never place tokens in commands, source files, logs, or chat. Never use
`--unsafe-verbose`.

## Discover before executing

Prefer live introspection over memorized syntax:

```bash
ntn --help
ntn <command> --help
ntn api ls
ntn api <path> --help
ntn api <path> --docs -X <METHOD>
ntn api <path> --spec -X <METHOD>
```

For an unfamiliar endpoint, inspect `--docs` or `--spec` before calling it.
Use `--json` for machine-readable output when a command supports it.

## Safety

- Read-only requests may run directly when needed for the user's request.
- Create, edit, upload, deploy, trigger, attach, pause, or resume only when
  the user requested that mutation.
- Before destructive or hard-to-reverse actions—trash, delete, detach, reset,
  overwrite, or a sync that can replace rows—state the target and impact and
  obtain explicit confirmation.
- Do not use confirmation-bypass flags such as `--yes` unless the user has
  explicitly confirmed the exact operation.
- After a mutation, retrieve the affected object or inspect command output to
  verify the result.
- Do not expose workspace, page, data-source, worker, or upload IDs unless the
  user needs them.

## Pages

Prefer Markdown commands for ordinary page content:

```bash
ntn pages get <page-id>
ntn pages create --parent page:<parent-id> < ./page.md
ntn pages edit <page-id> < ./page.md
ntn pages trash <page-id>
```

Read `ntn pages <subcommand> --help` before use. `pages edit` can delete child
content only when `--allow-deleting-content` is supplied; treat that flag as
destructive and require explicit confirmation.

## Data sources

Resolve or query data sources with:

```bash
ntn datasources resolve <database-id>
ntn datasources query <data-source-id> --limit 50 --json
```

Use `--filter` for simple queries. Use `ntn api` for advanced sorts,
pagination, schema changes, or unsupported options. Follow `next_cursor` until
`has_more` is false when complete results are required.

## API requests

`ntn api` supplies authentication and `Notion-Version`.

```bash
# GET; query parameters use ==
ntn api v1/users page_size==100

# String body fields use =
ntn api v1/pages parent[page_id]="$PARENT_PAGE_ID"

# JSON-typed values use :=
ntn api "v1/pages/$PAGE_ID" -X PATCH archived:=false

# Larger JSON bodies come from a file
ntn api v1/pages < create-page.json
```

Rules:

- No body means `GET`; a body defaults to `POST`. Use `-X` when needed.
- Use exactly one body source: inline fields, `--data`, or stdin JSON.
- Use `=` for strings, `:=` for typed JSON, and `==` for query parameters.
- Prefer bracket notation for nested keys containing spaces or punctuation.
- Use `--verbose` only for debugging; authorization is redacted by default.

## Files

Upload bytes from stdin, then attach the returned upload ID with `ntn api`:

```bash
ntn files create --json < ./file.pdf
ntn files create --external-url https://example.com/file.pdf --json
ntn files get <upload-id> --json
ntn files list --json
```

An upload is not attached automatically. Confirm status is `uploaded` before
attaching it. Unattached uploads can expire after one hour.

## Workers

Inspect `ntn workers --help` and the relevant subcommand help first:

```bash
ntn workers new <directory>
ntn workers list --json
ntn workers get <worker-id> --json
ntn workers deploy
ntn workers runs list
ntn workers runs logs <run-id>
```

Deploy from the intended worker project directory. Inspect `workers.json` and
the active workspace before deployment. Treat database attach/detach, sync
state reset, Worker deletion, environment pulls that overwrite a file, and
deployments as consequential mutations.

## Troubleshooting

Run `ntn doctor` first. For API failures, use `ntn --verbose api ...` and
inspect the HTTP status plus `x-request-id`. Do not reveal authentication
headers. If syntax is uncertain, return to `--help`, `--docs`, or `--spec`.

## References

Read [references/official-docs.md](references/official-docs.md) for the
authoritative CLI documentation index and upstream Skill provenance.
