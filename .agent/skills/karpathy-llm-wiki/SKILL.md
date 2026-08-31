---
name: karpathy-llm-wiki
description: Maintains the conversation-first LLM wiki for this workspace. Use when ingesting sources, answering from saved research memory, compiling topic notes, updating proof indexes, checking evidence, or when the user says "add to wiki", "query wiki", "lint wiki", "wiki-digest", "LLM wiki", or "Karpathy wiki". During wiki-digest, compile a settled thread in a background subagent when the user switches questions; the parent keeps interviewing.
---

# Karpathy LLM Wiki

Maintain a conversation-first research memory for the Jekyll site in `syt-nju.github.io/`.

## Background write-back

`/wiki-digest`, "add to wiki", or an explicit 写回 / 编译 request enables wiki maintenance for the rest of the session. Do not ask again whether to save notes.

**Auto-push is standing authorization.** Once wiki-digest is on, commit and push wiki artifacts in `syt-nju.github.io/` as soon as lint passes. Do not wait for the user to say push. The default “do not push unless asked” rule does not apply to these files. Wrong digest text is cheap to rewrite; waiting for a daily push prompt is not.

This covers: new `raw/` ingest, background note compile, and a live-note rewrite the user asked for in this session (`_wiki/`, `_data/wiki_proofs/`, `_data/wiki_topics.yml`, `wiki-log.md`). Never force-push. Never include skills, vendor, or untracked visual-reading files.

**Switching questions is the review.** Do not stop for a review-plan UI. The user reviews by asking the next question or correcting you.

The parent answers the current question only. Do not compile a settled thread in the parent: spawn instead. Exception: if the user asked to rewrite the live note (style, headings, drop a section), the parent edits, lints, commits, and pushes in that turn.

Spawn one background compile when the previous thread has a usable conclusion **on the main line** and any of:

- The user starts a new load-bearing question (a new cut, decision, or mechanism the note will still need), not a side question prompted by a word you dropped
- The user says 写回 / 阶段性写回 / 编译 / compile / update the note
- The user leaves research (site bugs, Pages, another topic) while a settled research thread is uncompiled

Do not spawn when:

- The new message is a follow-up on the same distinction
- You mentioned a term and they asked what it is; the answer does not change the main-line model
- The previous thread has no usable framing yet
- The message is only site/CSS/build debugging and nothing research-related is waiting to compile

Site debugging is not a note section. Still spawn if a prior research thread is uncompiled, then debug in the parent.

How: Task `generalPurpose`, `run_in_background: true`. Do not wait or poll. At most one compile subagent per topic; if one is running, keep answering and queue the packet. Packet, compile, lint, commit, and push: `references/background-compile.md`.

## Architecture

- `syt-nju.github.io/raw/`: immutable source material. It is excluded from the built website but committed to the public repository.
- `syt-nju.github.io/_wiki/`: clean reader-facing topic notes, organized as `_wiki/<topic>/<slug>.md`.
- `syt-nju.github.io/_data/wiki_proofs/`: hidden proof indexes keyed by topic and note section. These point note claims back to raw files, source sections, and short proof excerpts.
- `syt-nju.github.io/_data/wiki_topics.yml`: ordered topic definitions used by the website.
- `syt-nju.github.io/wiki-log.md`: append-only operation log, excluded from the built website.

If the current directory is already the site root, omit the `syt-nju.github.io/` prefix.

## Product Contract

The Wiki is a conversation-first research database for LLM post-training, not a public encyclopedia, paper-summary collection, or citation-heavy blog.

- The front end records the user's corrected mental model after interview. Assume a reader with a similar background. Organize sections in the order of the user's **load-bearing** questions, not every follow-up.
- A new `##` section is only justified if the question produced a cut that the main line still needs. Judge relevance from what the answer actually is. If the user only asked because you mentioned a word, and the answer is "this is a pipeline statistic / not part of the loss / not the thing we are talking about", do not make a section. Merge a related aside into the parent section in one or two sentences, or omit it.
- Section titles follow the user's cut, e.g. `sampled-token v.s. RL 正则项`, not a lecture prompt such as `sampled-token 成本为什么像 RL 正则`.
- Interview answers and note claims about a mechanism, loss, or trainer rewrite must be locatable in declared `raw/` (or another source the user named as authority). If it is not there, say so. Do not fill the gap by deriving how GRPO / PPO / some other script "would" be edited.
- Write the accepted understanding, not a polished answer that the user never signed off on. If they neither restated 「我的理解是…」 nor challenged the reply, treat it as accepted and write it as-is — unless the reply invented a loss or pipeline the sources never stated; that invention is not accepted, drop it.
- Start the section with the conclusion. If they challenged a reply, put the distinction inside the argument (计算路径相同，角色不同), not a lecture opener such as 「容易把 A 听成 B」 / 「容易和邻居混」 / 「容易以为」.
- Name mechanisms with checkable objects: the prefix the student generated, tokens in the student's support, prefixes that appear in the rollout, trajectory / rollout length, top-k overlap, probability mass, $V$-wide tensors in HBM. Do not substitute motion for those objects: 走到 / 落到 / 落在 / 拉 / 收 / 漂 / 拧 / 往 teacher 拉.
- Write complete propositions the user can reread as their own notes. Do not compress into slogans (只管 X，不管 Y).
- Keep source names, quotes, and A-vs-B literature off the public prose. Disagreement is 「观点不一致」 plus the two substance claims. Proof lives in `_data/wiki_proofs/`. A Sources list at the end is enough for the reader.
- The back end is a lightweight proof index so later edits can recover evidence. The public page should stay readable and low-noise.

## Page Roles

- Primary topic note: normally `_wiki/<topic>/overview.md`. This is the reader-facing note for the topic, organized by the user's evolving concerns and conversation path.
- Note sections: a `##` for a load-bearing cut on the user's thought path, e.g. "sampled-token v.s. RL 正则项". Not every follow-up.
- Supporting pages: create separate concept, comparison, disputed, or system pages only when the primary topic note becomes too large or when a reusable evidence anchor is needed.
- Proof index: `_data/wiki_proofs/<topic>.yml` stores hidden source support for note sections. It is for agent maintenance, not reader presentation.

## Page Design

Topic notes follow the user's thought path, not a source TOC and not the agent's lecture outline. A section is justified when a thread produced a load-bearing cut the user is likely to reopen.

- Prefer updating the primary topic note over creating many public pages.
- Write the accepted mental model. Compile must not silently correct it.
- Headings use the user's comparison or cut (`sampled-token v.s. RL 正则项`), not `为什么像…` lecture titles.
- Do not promote incidental follow-ups into `##` sections. If the payload is "pipeline metric / not this loss", omit it.
- Do not write a prose Overview or an in-article question list. Front-matter `summary` orients. Section `##` headings become the sidebar TOC on single-article topics. Do not put `## Overview` or `## 提问顺序` at the top. Do not recreate that slot with `### <page title>` under the first question.
- If the user asked to change wording, headings, or drop a section, change only that. Do not rewrite the whole file. Do not add, restore, or reorder `##` / `###` to satisfy term-anchor convenience.
- The page title is not a definition heading. Put `{#id}` on the load-bearing `##` when the term is the topic itself. `### reverse KL` is a term heading; `### On-Policy Distillation` on an OPD page is the Overview slot coming back.
- If they moved on without restating or challenging, write the answer as accepted. If they challenged, nest the distinction in the explanation; do not open with a mix-up warning.
- Keep the prose clean. No source names, 原文 links, or A-paper-vs-B-paper in the body. Disagreement is 「观点不一致」 plus the two substance claims, not 「一边是 / 另一边是」. Term links to definition headings are fine.
- Name mechanisms with checkable quantities. Do not invent opaque metaphors or motion verbs around formulas (走到 / 落到 / 落在 / 拉 / 漂).
- Use supporting pages only when a section becomes too large, disputed, or repeatedly reused as evidence.
- Preserve source-specific details in the proof index.
- When a later conversation actually changes the user's understanding, rewrite the section rather than appending a second explanation.

## Proof Indexes

Proof indexes are lightweight YAML files in `_data/wiki_proofs/<topic>.yml`. They exist so future edits can quickly recover why a note says what it says.

Each proof entry should be keyed by note section and include:

- `note_path`: the clean reader-facing note.
- `section_id`: the note section anchor.
- `claims`: short claim labels or prose snippets from the note.
- `proof`: raw file path, source title or URL, source section, and a short quoted excerpt or exact table reference.
- `status`: `solid`, `partial`, `disputed`, or `speculative`.

Do not build a full claim graph by default. The proof index is an editing aid, not the front-end product.

## Ingest

1. Fetch the complete source. Record its URL or origin, author, publication date, collection date, license, and completeness.
   - If access is blocked, save all available text, set `Completeness: Partial`, explain the retrieval failure, and never infer beyond that material.
2. Save it to `raw/<topic>/<published-date>-<slug>.md`. When the publication date is unknown, use `<slug>.md`. Never modify an existing raw source; use a new file for a revised source.
3. Search `_wiki/`, `_data/wiki_proofs/`, and `raw/` for the source's concepts and aliases.
4. State one disposition:
   - `Interview`: use the source to answer the user's active questions before writing.
   - `Update note`: a background subagent compiles the settled thread into the primary topic note.
   - `Update proof`: a background subagent adds or adjusts hidden proof support for existing note sections.
   - `Supporting page`: a background subagent creates or updates a justified concept, comparison, disputed, or system page only when the primary note would become too large or the anchor is reused.
   - `Disputed`: preserve conflicting claims in the note and proof index.
   - `No material`: keep the raw source and stop without forcing an article.
5. Interview the current question from raw and existing notes. Do not compile the thread the user is still on.
6. When they switch questions or ask to write back, spawn a background compile of the settled thread. Do not compile in the parent. Packet and git rules: `references/background-compile.md`.
7. The subagent rewrites the matching note section, updates the proof index, appends `wiki-log.md`, lints, commits, and pushes.

The repository is public. Do not treat attribution as permission: preserve license metadata and tell the user when a source does not clearly allow redistribution, but follow the user's explicit publication decision.

## Query

1. Read `_data/wiki_topics.yml`, then search `_wiki/`, `_data/wiki_proofs/`, and `raw/` using the question's terms and synonyms.
2. Open the matching raw excerpts before answering. Mechanism, loss, and "how do I change trainer X" claims need a paragraph in `raw/` (or another authority the user named). If that trainer rewrite is not in the sources, say 「raw 里没有」; do not derive it. Complete propositions, checkable objects, no motion metaphors. If they challenge a point, name the mix-up and correct it in the dialogue.
3. If the answer depends on proof details, read the matching proof index and raw excerpt before answering.
4. Cite project files only when useful, e.g. `[Title](syt-nju.github.io/_wiki/<topic>/<slug>.md)`.
5. Do not write wiki files in the parent. Spawn a background compile only when Background write-back says to. Otherwise do not write files unless the user asks to archive the answer.

Never claim the wiki has no relevant material until topic metadata, topic notes, proof indexes, and raw full-text search are empty.

## Lint

Run from the workspace root:

```bash
python3 .cursor/skills/karpathy-llm-wiki/scripts/lint_wiki.py syt-nju.github.io
```

The lint script requires Python 3 and PyYAML. It checks required front matter, topic placement, source URL schemes, linked raw files, proof index structure, precise evidence, and internal Wiki links. Fix structural issues automatically when unambiguous. Never silently change a factual claim to satisfy evidence lint; report the mismatch or correct it from the source.

## Conventions

- Use standard Markdown and canonical website links such as `/wiki/agent-training/example/`.
- Keep topic nesting to one level.
- Use lowercase kebab-case paths.
- Set every article's `lang` to `zh-CN` or `en`; Chinese is the default language for new interface copy.
- This site is Kramdown + MathJax 2. Never write `\(...\)` or `\[...\]` in `_wiki/`: Kramdown strips the backslash, so `\[` becomes a literal `[` and the formula stays raw. Inline math uses `$...$`. Display math uses a `$$` line, the formula, then a closing `$$` line. Follow `_wiki/llm-quantization/linear-quantization.md`.
- Do not put LaTeX backslash escapes such as `\(` inside double-quoted YAML. Proof-index quotes must be valid YAML or GitHub Pages fails while loading `_data/`.
- `updated` changes only when knowledge changes, not for formatting edits.
- Summaries are one sentence and suitable for search results.
- Add a topic to `_data/wiki_topics.yml` before creating its first article.
- Keep raw source wording faithful; synthesized articles should reorganize rather than copy it.
- First use of a field term must link to the heading that defines it. `{#id}` only on a heading line (`##` / `###`). Never `**term** {#id}` in a paragraph. If the term is the page topic, use the question `##`, not a child heading that repeats the page title.
- A stable claim should have proof coverage in `_data/wiki_proofs/<topic>.yml`. Do not put source names on the public note.
- Do not add 详见 after a paragraph that already explains the idea. Use links as enrichment, not as replacement prose.
- Use links by semantic role:
  - Term links point to the definition heading.
  - Do not put source names or 原文 URLs in the body; they belong in the end Sources list and the proof index.
  - See Also links are navigation only; they must not be required for understanding the article.

## References

- Use `references/raw-template.md` for source files.
- Use `references/topic-note-template.md` for conversation-first topic notes.
- Use `references/proof-index-template.yml` for `_data/wiki_proofs/<topic>.yml`.
- Use `references/background-compile.md` when spawning or running a note compile subagent.
- Use `references/article-template.md` only for justified supporting Wiki articles.
