---
name: deepxiv-baseline-table
description: "Build an evidence-backed comparison table for a research topic by screening papers and extracting baselines, datasets, metrics, reported scores, code availability, and evaluation settings. Use only for baseline surveys, benchmark roundups, method-comparison tables, or requests asking which papers evaluated on what; do not use for general paper lookup or trending-paper digests."
---

# DeepXiv Baseline Table

Produce a comparison-ready baseline survey. This skill owns candidate screening, evidence extraction, comparability checks, and table/report requirements.

## Dependency and boundary

Use `deepxiv-cli` as the source of truth for DeepXiv command syntax and semantics. Follow its staged retrieval pattern:

`search` → `paper --brief` → `paper --head` → selected `paper --section`

Do not duplicate or reinterpret CLI options here. If installed behavior is uncertain, check `deepxiv <command> --help`. Do not use this workflow for a single-paper read or a trending digest.

## Workflow

1. Confirm the topic, date range, required comparison fields, and output path. Apply sensible defaults only when they do not materially change scope.
2. Search broadly with the user's terms, then use close query variants only when coverage is incomplete or results are noisy.
3. Brief every candidate before deeper reading.
4. Retain papers that directly address the topic and provide usable empirical evidence.
5. Prioritize empirical, benchmark, and comparison papers. Use code availability as a prioritization signal, not as proof of quality.
6. Inspect retained paper structure with `--head`, then read only sections needed to verify datasets, evaluation setup, metrics, and scores.
7. Record each fact with its evidence depth: brief, head metadata, or named section.
8. Build the table and call out rows that are not directly comparable.

Use a primary set for strong, directly relevant baselines and an optional secondary set for adjacent work. Exclude loosely related, purely conceptual, or unverifiable candidates unless the user explicitly wants them.

## Extraction contract

Extract these fields when supported by retrieved evidence:

- title and paper identifier
- paper URL
- code URL
- open-source status: `Yes`, `No`, or `Unknown`
- main task or method
- datasets and benchmarks
- metrics and paper-reported scores
- evaluation setting needed to interpret scores
- evidence source or sections checked
- concise comparability caveat

Use `Unknown` or `Not clearly stated` for missing evidence. Never infer a code release from a repository mention, copy a score without its metric and setting, or present numbers from incompatible tasks as a ranking.

## Output contract

Unless the user requests another format, write a Markdown file named:

```text
<topic>-baseline-table-YYYY-MM-DD.md
```

Include:

1. Scope: topic, search window, source, and selection criteria.
2. Summary: candidates found, papers retained, papers with verified public code, and recurring benchmark families.
3. Baseline table:

```md
| Paper | URL | Code status | Code URL | Task | Datasets / Benchmarks | Metrics / Scores | Evaluation setting | Evidence / Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
```

4. Inclusion notes: important exclusions, rows based only on briefs, and rows verified through experiment/result sections.
5. Observations: recurring datasets, meaningful comparisons, and unresolved evidence gaps.

Keep cells compact. Separate paper-reported facts from your synthesis, mark incomplete coverage, and explain when the table mixes different subtasks or experimental settings.
