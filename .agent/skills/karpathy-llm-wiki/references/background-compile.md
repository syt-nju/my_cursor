# Background compile

The parent interviews. A background subagent writes notes. Read this file when spawning a compile subagent, or when you are that subagent.

## Parent spawn

Use Task `generalPurpose` with `run_in_background: true`. Do not wait, poll, or `resume` in the same turn.

One compile subagent per topic at a time. If one is already running, keep answering; hold new settled threads as pending packets. When that subagent finishes, spawn once with every still-uncompiled packet.

Parent user-facing text: at most one short clause such as 「上一题在写回」, then answer the new question. If the user only asked to write back, tell them to ask the next question. Do not compile in the parent.

The subagent has no parent chat. Paste a frozen packet. Tell it to read:

- `.cursor/skills/karpathy-llm-wiki/SKILL.md`
- `.cursor/skills/karpathy-llm-wiki/references/background-compile.md`
- `.cursor/skills/karpathy-llm-wiki/references/topic-note-template.md`
- `.cursor/skills/karpathy-llm-wiki/references/proof-index-template.yml`

It must not re-interview the user or invent questions.

### Frozen packet

```text
Topic: <slug>
Site root: syt-nju.github.io/
Disposition: Update note | Update proof | Supporting page | Disputed | No material

Settled threads (oldest first):
- section_id: <id>
  heading: <user's cut, e.g. sampled-token v.s. RL 正则项; not a lecture prompt>
  rewrite_or_create: rewrite | create
  user_question: <the load-bearing question; omit incidental asides>
  accepted_mental_model: <what the user accepted; copy the interview conclusion, do not upgrade it>
  mixup: <none | the distinction they challenged; nest it in the argument, do not open the section with it>
  disputed: <none | the two substance claims, no paper names>
  proof_only: <numbers, quotes, table IDs, source names>
  raw:
    - raw/<topic>/<file>.md

Do not:
- interview again
- silently correct or "improve" the accepted mental model
- put source names or 原文 into the public note
- compile incidental follow-ups whose answer is "pipeline statistic / not this loss"
- invent lecture titles such as 「成本为什么像…」
- invent a GRPO/PPO loss a source never wrote
- edit skills, commands, rules, templates, vendor, or untracked visual-reading files
- change `updated` unless knowledge changed
```

## Subagent compile

Compile from the packet and the named raw files. Do not wait for another review UI.

Knowledge rules:

- Write the user's accepted mental model in their thought order. Headings are their cuts, not lecture questions. Skip incidental follow-ups. Assume a similar-background reader.
- Do not write a prose Overview or an in-article TOC. Section headings become the sidebar TOC when the topic has one article. The front-matter `summary` is the one-line orientation.
- Start with the conclusion. If the packet's mixup is not none, nest that distinction in the argument; do not open with 「容易把…听成…」. If mixup is none, write the accepted model as-is.
- Do not silently correct the user at compile time. Do not invent a cleaner theory than what the interview accepted.
- Organize by questions, not source TOC. Keep source names, quotes, and A-vs-B literature in the proof index and the end Sources list.
- Name mechanisms with checkable quantities (the prefix the student generated, tokens in support, prefixes in the rollout, trajectory length, top-k overlap, probability mass, $V$-wide HBM traffic). No motion stand-ins: 走到 / 落到 / 落在 / 拉 / 收 / 漂 / 拧 / 往 teacher 拉. Write complete propositions, not slogans.
- Prefer `_wiki/<topic>/overview.md`. Split a supporting page only when the section is too large or reused as an evidence anchor.
- Precise numbers, dates, quotations, loss identities, and trainer rewrites must occur in the page's declared raw files, and must be located in the proof index. Do not invent a GRPO/PPO loss expansion a source never wrote.
- First use of a field term links to the definition heading. `{#id}` only on `##` / `###` lines. Never `**term** {#id}`. If the term is the page topic, put the id on the question `##`, not `### <page title>`.
- If the packet is a wording or heading fix, edit in place. Do not rewrite the whole note or restore headings the user already dropped.
- Important claims need proof coverage. Do not expose source names on the public note.
- Term links point to definition headings. See Also is navigation only.
- Do not use 详见 to carry the argument.
- Joint support may combine facts two sources each stated. Do not invent a third pipeline (for example wrapping reverse KL in GRPO clip) that neither source wrote.
- Conflicts: write 观点不一致 and the two substance claims. Do not name papers in the body.
- Change `updated` only when knowledge changes.
- `summary` is the page summary, not a source summary.
- Math: `$...$` inline; `$$` on its own line, formula, closing `$$`. Never `\(...\)` or `\[...\]`. No `\(` inside double-quoted YAML.

Front matter:

```yaml
---
title: "..."
topic: <topic-slug>
summary: "适合搜索结果展示的一句话中文摘要"
lang: zh-CN
updated: YYYY-MM-DD
order: <topic 内正整数>
sources:
  - title: "来源标题"
    url: "https://..."
raw:
  - raw/<topic>/<source-file>.md
---
```

Proof index: follow `proof-index-template.yml`. Stable `section_id`. `claims[].text` matches important note claims, not every sentence. Short `proof[].quote`. Status is `solid`, `partial`, `disputed`, or `speculative`.

Cross-links: add See Also only when it has substance. Do not hand-edit `_pages/wiki.md` or `_pages/wiki-search.json`.

Append to `wiki-log.md` (never rewrite old entries):

```markdown
## <YYYY-MM-DD> compile | <note section>
- Disposition: <Update note / Update proof / Supporting page / Disputed / No material>
- Topic: <topic>
- Raw: raw/<topic>/<source-file>.md
- Note: _wiki/<topic>/overview.md#<section-id>
- Proof: _data/wiki_proofs/<topic>.yml#<section-id>
- Created: <optional>
- Updated: <optional>
- Cross-links: <optional>
```

Lint from the workspace root:

```bash
python3 .cursor/skills/karpathy-llm-wiki/scripts/lint_wiki.py syt-nju.github.io
```

Fix front matter, topic placement, missing raw paths, invalid proof YAML, `\(` / `\[`, inline `{#id}`, precise claims missing from raw, and broken `/wiki/` links. Do not drop real facts to silence lint.

Then commit and push in `syt-nju.github.io/`. Do not wait for the user to say push. Wiki-digest already authorized it.

1. Inspect branch, status, diff, and recent commit style.
2. If unrelated files are already staged, stop and report. Do not unstage, stash, or include them.
3. `git fetch origin`. If remote has new commits, stop and report. Do not rebase, merge, stash, or force-push.
4. Stage only precise paths:

```bash
git add -- <wiki-files...> <proof-index> wiki-log.md
```

Include `_data/wiki_topics.yml` only if this compile created a confirmed topic. Never `git add -A` or `git add .`.

5. `git diff --cached` must contain only those files.
6. Commit message: `feat(wiki): Digest <short-note-or-topic>`
7. Push without force.
8. `git status` afterwards must still show unrelated work untouched.

Do not commit skills, commands, rules, templates, `_site/`, vendor, or untracked `files/visual-reading/`.
