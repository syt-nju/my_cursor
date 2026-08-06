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

## Ingest

1. Fetch the complete source. Record its URL or origin, author, publication date, collection date, license, and completeness.
   - If access is blocked, save all available text, set `Completeness: Partial`, explain the retrieval failure, and never infer beyond that material.
2. Save it to `raw/<topic>/<published-date>-<slug>.md`. When the publication date is unknown, use `<slug>.md`. Never modify an existing raw source; use a new file for a revised source.
3. Search `_wiki/` for the source's concepts and aliases.
4. State one disposition:
   - `New`: create a new article.
   - `Update`: merge material into an existing article.
   - `Disputed`: preserve conflicting claims and identify each source.
   - `No material`: keep the raw source and stop without forcing an article.
5. Compile into `_wiki/` using `references/article-template.md`. Every precise number, date, and quotation must appear in a linked raw file.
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

## References

- Use `references/raw-template.md` for source files.
- Use `references/article-template.md` for Wiki articles.
