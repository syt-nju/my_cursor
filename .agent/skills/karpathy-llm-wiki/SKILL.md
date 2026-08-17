---
name: karpathy-llm-wiki
description: Maintains the Jekyll-backed LLM wiki for this workspace. Use when ingesting sources, adding or updating Wiki pages, querying saved knowledge, checking citations, or when the user says "add to wiki", "query wiki", "lint wiki", "LLM wiki", or "Karpathy wiki".
---

# Karpathy LLM Wiki

Maintain a compounding public knowledge base for the Jekyll site in `syt-nju.github.io/`.

## Architecture

- `syt-nju.github.io/raw/`: immutable source material. It is excluded from the built website but committed to the public repository.
- `syt-nju.github.io/_wiki/`: synthesized public knowledge pages, organized as `_wiki/<topic>/<slug>.md`.
- `syt-nju.github.io/_data/wiki_topics.yml`: ordered topic definitions used by the website.
- `syt-nju.github.io/wiki-log.md`: append-only operation log, excluded from the built website.

If the current directory is already the site root, omit the `syt-nju.github.io/` prefix.

## Page Roles

- `overview.md`: the topic-level problem map. It should summarize the core questions, stable claims, open disputes, topic boundaries, and links to deeper pages. It must not become a chronological paper list, an inventory of ingested systems, or a place to paste per-source summaries.
- Concept pages: synthesize one concept, mechanism, or design dimension across sources.
- Comparison and disputed pages: compare methods or preserve conflicting claims with source attribution.
- System pages: describe a named system, framework, benchmark, or artifact when it will be reused as an evidence anchor. System pages are useful secondary entry points, but they are not the topic backbone.

## Page Design

Wiki pages are the topic's problem cuts, not a source's table of contents. Every ingest must reconsider whether the current map still matches field-level shared concerns.

- A page is justified only if later sources would naturally update it — a reusable design dimension, comparison, or dispute, not a chapter, experiment, default hyperparameter, or one-off application from the current article.
- Source-specific details belong as sections on an existing concept/comparison page, or stay in raw. Do not promote them to peer pages.
- Do not pre-create pages to reserve space for papers not yet ingested. Split when a second source actually needs the cut.
- A new source can require restructuring: merge pages overfit to an earlier article, split only when the new source shows a reusable dimension, rename if the title is source-local.
- Lightly check neighboring literature or surveys to see how the field cuts the problem. That check is for page design, not a second ingest.

## Ingest

1. Fetch the complete source. Record its URL or origin, author, publication date, collection date, license, and completeness.
   - If access is blocked, save all available text, set `Completeness: Partial`, explain the retrieval failure, and never infer beyond that material.
2. Save it to `raw/<topic>/<published-date>-<slug>.md`. When the publication date is unknown, use `<slug>.md`. Never modify an existing raw source; use a new file for a revised source.
3. Search `_wiki/` for the source's concepts and aliases. Then check page design against field-level cuts, not the source's section list.
4. State one disposition:
   - `New`: create a new concept, comparison, disputed, synthesis, or justified system article.
   - `Update`: merge material into one or more existing articles.
   - `Disputed`: preserve conflicting claims and identify each source.
   - `No material`: keep the raw source and stop without forcing an article.
   Disposition may also restructure existing pages (merge, split, rename) when the current map is overfit to earlier sources.
5. Compile into `_wiki/` using `references/article-template.md`. Every precise number, date, and quotation must appear in a linked raw file.
   - Default to concept, comparison, disputed, or synthesis pages. Create a system page only when the system itself is likely to be referenced repeatedly, has coupled architecture or protocol details that would be lost if split apart, or needs to serve as a stable evidence anchor.
   - Fold source-local recipes, implementations, and application case studies into those pages rather than minting a page per section.
   - Update `overview.md` only when the topic map changes: a new subproblem, stable claim, dispute, boundary, or navigation path appears. Do not add a long paper or system summary to overview merely because a new source was ingested.
6. Search for related articles and update materially affected cross-links.
7. Append the disposition, raw path, and touched articles to `wiki-log.md`.
8. Run the lint command before reporting completion.

The repository is public. Do not treat attribution as permission: preserve license metadata and tell the user when a source does not clearly allow redistribution, but follow the user's explicit publication decision.

## Query

1. Read `_data/wiki_topics.yml`, then search all of `_wiki/` using the question's terms and synonyms.
2. Read the matching articles and synthesize from them before using general model knowledge.
3. Cite project files as `[Title](syt-nju.github.io/_wiki/<topic>/<slug>.md)`.
4. Do not write files unless the user asks to archive or update the answer.

Never claim the wiki has no relevant material until both topic metadata and full-text search are empty.

## Lint

Run from the workspace root:

```bash
python3 .cursor/skills/karpathy-llm-wiki/scripts/lint_wiki.py syt-nju.github.io
```

The lint script requires Python 3 and PyYAML. It checks required front matter, topic placement, source URL schemes, linked raw files, precise evidence, and internal Wiki links. Fix structural issues automatically when unambiguous. Never silently change a factual claim to satisfy evidence lint; report the mismatch or correct it from the source.

## Conventions

- Use standard Markdown and canonical website links such as `/wiki/agent-training/example/`.
- Keep topic nesting to one level.
- Use lowercase kebab-case paths.
- Set every article's `lang` to `zh-CN` or `en`; Chinese is the default language for new interface copy.
- `updated` changes only when knowledge changes, not for formatting edits.
- Summaries are one sentence and suitable for search results.
- Add a topic to `_data/wiki_topics.yml` before creating its first article.
- Keep raw source wording faithful; synthesized articles should reorganize rather than copy it.
- First use of a field term must link to the wiki page or heading that defines it. Give definition headings explicit IDs such as `{#exposure-bias}` so overview can deep-link.
- A stable claim should be clickable twice: the concept page that unpacks it, and the original source URL that introduced or evidenced it. The footer `sources` list is not a substitute for in-body links.

## References

- Use `references/raw-template.md` for source files.
- Use `references/article-template.md` for Wiki articles.
