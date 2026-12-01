---
name: decision-log
description: Maintain a project's decision log (e.g. docs/decisions.md) as numbered, user-confirmed D entries that record what was decided, why, and what it replaces, while keeping results, run details, and current-state pointers out of it and keeping it consistent with handoff tickets. Use when the user confirms a rule, scope, definition, or method change; when a ticket review settles a question; when asked to record, look up, or audit a decision (决策、决策日志、Dxx); or before editing an existing decisions.md.
---

# Decision Log

The log answers one question: what did we decide, why, and what did that
replace. It is not a lab notebook. Each kind of content has exactly one home,
so nothing is maintained in two places:

| Content | Home |
| --- | --- |
| A rule, scope, definition, or method the user confirmed; its reason; what it replaces | decision entry |
| Commands, models, concurrency, budgets, execution logs | ticket (`.cursor/skills/task-handoff/SKILL.md`) |
| Scores, counts, error cases, tables | ticket review, or the project's evidence doc |
| Current defaults: latest data file, default config, active systems | the project README's "现状" section, overwritten in place |
| Open questions | the "待定" section at the end of the log |

A decision may cite the one or two numbers that justify it, inside 理由. If you
find yourself writing "结果为 X，`script` 默认用它" or a score table, put it in
its home and leave a pointer.

## Entry format

```markdown
## YYYY-MM-DD

### D<n> <标题：一句话说清定了什么>

- 背景：（可选）触发这条决定的问题，一两句。
- 决定（用户确认）：可以脱离上下文直接执行的规则。
- 理由：
- 取代：D<m> 中"……"。（没有就省略这一行）
- 落地：T<xxx>；代码 `path`；产物 `runs/...`。（只写指针，不超过三行）
```

- IDs are sequential and never reused. Add a date heading only when the date
  changes.
- One decision per entry. A later refinement is a new entry, not "修订 v3.1"
  sub-bullets nested under the old one.
- Only decisions that change what the project does or claims go in the log.
  Agent-side implementation choices stay in code and commit messages.
- Mark the user's confirmation in 决定. Never write a decision the user has not
  confirmed; record it under 待定 and ask.

## Superseding

- Never rewrite an old entry's content. Write a new entry whose `- 取代：` line
  names the old ID and the exact part replaced.
- Then append a back-pointer to the old heading, e.g.
  `### D25 代码规范单独处理（部分被 D30 取代）`, or `（被 D30 取代）` when
  fully replaced. Besides typos and broken paths, this is the only edit
  allowed on old entries.
- When a 待定 item is settled, delete it from 待定 and write the entry.

## Linking with tickets

When the project also uses task-handoff tickets:

- A ticket's header carries `- 依据：Dxx` for the decisions it implements.
- A ticket review that settles a question with the user produces a Dxx entry
  and says "见 Dxx"; the numbers stay in the review.
- A decision that makes a ticket's plan moot sets that ticket to 已取消 (not
  run) or 已关闭 (ran, then superseded), with "见 Dxx", in the same change.
- Decisions point to tickets in 落地; tickets point to decisions. Never copy
  text in either direction.

## Checking

After editing, run:

```bash
python3 .cursor/skills/decision-log/scripts/check_log.py <decisions.md> --tasks <handoff/tasks>
```

It reports ERROR for duplicated or out-of-order IDs and for 取代 lines that
name unknown IDs, and WARN for superseded entries missing a back-pointer and
for tickets cited by a decision that are still open. Fix errors. For each
warning, either fix it or confirm the ticket is legitimately in progress.

The script only reads `- 取代` lines. When a replacement is stated inline
elsewhere (for example "取代 D27 落地中的做法" inside 决定), add the
back-pointer by hand.

Lookup: `rg '^### D' docs/decisions.md` lists entries; `rg -n '\bD30\b' docs`
traces where a decision is cited.

## Existing logs

Do not restructure an existing log retroactively unless the user asks. Apply
these rules to new entries, add back-pointers, move current-state pointers to
the README, and fix ticket statuses the checker reports.
