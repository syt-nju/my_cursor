---
name: deepxiv-cli
description: "Use DeepXiv as a general-purpose academic-paper CLI for ad hoc search, individual paper lookup, targeted section reading, supported-source retrieval, and CLI troubleshooting when no dedicated DeepXiv workflow applies. For baseline surveys or comparison tables use deepxiv-baseline-table; for trending, hot-paper, or weekly digests use deepxiv-trending-digest."
---

# DeepXiv CLI

Treat this skill as the command-semantics reference for DeepXiv. Keep research-specific screening, comparison, ranking, and report requirements in the dedicated workflow skills.

## Route the request

- Use `deepxiv-baseline-table` for baseline surveys, benchmark comparisons, dataset/score tables, or open-source comparisons.
- Use `deepxiv-trending-digest` for trending-paper roundups, hot-paper summaries, weekly digests, or reading recommendations from trending results.
- Use this skill directly for all other DeepXiv searches, lookups, reads, retrieval tasks, and CLI diagnostics.

## Verify syntax

Prefer the installed CLI help when behavior may vary by version:

```bash
deepxiv --help
deepxiv <command> --help
```

Do not infer unsupported flags. Preserve IDs exactly as returned by DeepXiv.

## Core command reference

### Search

```bash
deepxiv search "agent memory" --limit 5
deepxiv search "transformer" --categories cs.AI,cs.CL --min-citations 100
deepxiv search "vision models" --date-from 2024-01-01 --date-to 2024-12-31 --format json
```

`deepxiv search QUERY` searches arXiv by default. It supports result limits, pagination, category/author/organization/venue/date/citation filters, JSON output, and bioRxiv or medRxiv source switches. The `--mode` option is deprecated and has no effect in the current unified retrieval endpoint.

### Read an arXiv paper

```bash
deepxiv paper 2409.05591 --brief
deepxiv paper 2409.05591 --head
deepxiv paper 2409.05591 --section Introduction
deepxiv paper 2409.05591 --preview
deepxiv paper 2409.05591 --raw
```

- `--brief`: title, TLDR, keywords, citations, and GitHub URL when available.
- `--head`: metadata and paper structure as JSON.
- `--section NAME`: one named section.
- `--preview`: approximately the first 10,000 characters.
- `--raw` or no read selector: full paper content.
- `--popularity`: social-impact metrics.
- `--format markdown|json`: output format.

Use `--biorxiv` or `--medrxiv` with `deepxiv paper` when the identifier is a DOI from that source.

### Other retrieval commands

```bash
deepxiv trending --days 7 --limit 10 --json
deepxiv pmc PMC544940 --head
deepxiv pmc PMC544940
```

`deepxiv trending` returns trending arXiv papers for a 7-, 14-, or 30-day window. `deepxiv pmc` accepts a PMC identifier and returns metadata with `--head` or the paper data without it. The CLI also exposes `biorxiv`, `medrxiv`, `sc`, and `wsearch`; inspect each command's help before use.

### Agent and diagnostics

```bash
deepxiv agent config
deepxiv agent query "What are the latest papers about agent memory?"
deepxiv token
deepxiv health
deepxiv debug
```

Use `config` to configure the token, `token` to inspect token information, and `health` or `debug` for diagnostics.

## General reading workflow

1. Search with `--format json` when results need programmatic filtering.
2. Screen candidate papers with `--brief`.
3. Inspect a retained paper with `--head`.
4. Read only the necessary named sections with `--section`.
5. Fetch full content only when the request requires it.
6. State whether a conclusion came from search metadata, a brief, metadata/head output, a section, or full text.

Never claim that code, a metric, a dataset, or a paper section exists unless the retrieved output supports it.
