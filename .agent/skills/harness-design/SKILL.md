---
name: harness-design
description: Explicitly orchestrates documented feature work from confirmed requirements through lightweight architecture, incremental implementation, independent verification, and scoped commits. Use when the user asks for harness design or an end-to-end workflow tracked by design documents.
---

# Harness Design

Manage a feature through two explicit phases:

- **Design phase**: confirm requirements and create a lightweight architecture.
- **Execution phase**: implement one confirmed feature at a time, verify it, and commit only its relevant changes.

## Required project guidance

On entry, read `.cursor/skills/karpathy-guidelines/SKILL.md` if it exists. Apply these principles throughout:

- Surface assumptions and tradeoffs before coding.
- Choose the minimum design and code that satisfy confirmed requirements.
- Keep every edit within the current feature's scope.
- Define verifiable acceptance criteria and iterate until they pass.

Treat clear overengineering, speculative scope, unrelated edits, or hidden assumptions as verification failures.

## Managed documents

Use these files by default:

- `docs/feature-requirements.md`: approved requirements, features, acceptance criteria, and open questions.
- `docs/framework-design.md`: concise and stable architecture.
- `docs/implementation-todo.md`: mutable implementation tasks and progress.

If the user requests other paths, use them. If equivalent documents already exist, propose a mapping and get confirmation once before using it consistently.

## Choose the active phase

Inspect the managed documents before acting:

1. Use the **Design phase** when the requirements or framework document is missing, empty, or only a placeholder.
2. Use the **Execution phase** when both contain substantive, confirmed content. Create the todo document if missing.
3. Tell the user which phase is active.
4. If requirements or architecture must change during execution, pause implementation and propose returning to the Design phase for that scope.
5. Do not change phases without telling the user and receiving confirmation.

## Design phase

The goal is to establish confirmed requirements, a minimal architecture, and an initial implementation tracker.

### Requirements

Treat `docs/feature-requirements.md` as the product source of truth.

- Ask targeted questions instead of resolving ambiguity by assumption.
- Before editing requirements, restate the proposed changes and get explicit user confirmation.
- Express features in testable, implementation-independent terms.
- Keep uncertainty visible as open questions.
- Prefer fewer cohesive features over many fine-grained ones.
- Include only features tied directly to a stated or confirmed user need.
- Use stable IDs such as `F-001` when features must be traced across documents, verification, and commits.

Choose a document structure that fits the project. For each feature, include enough information to verify it, usually:

- user value and required behavior
- acceptance criteria
- dependencies
- status
- open questions

### Framework design

Keep `docs/framework-design.md` concise, stable, and abstract.

- Record only architecture needed by confirmed features.
- Prefer simple module boundaries and reusable interfaces.
- Update it only for meaningful architectural changes, after briefly explaining why.
- Put task-level implementation details in the todo document.
- Avoid speculative extension points and premature abstractions.

Useful sections, when relevant:

- Overview
- Core abstractions
- Module boundaries
- Data flow or lifecycle
- Invariants
- Deferred decisions

Aim for one screen for a small project and two or three screens for a medium project.

### Implementation todo

Use `docs/implementation-todo.md` as a working tracker, not a design authority.

- Link tasks to feature IDs when present.
- Keep tasks small enough to implement and verify.
- Mark current, blocked, completed, and skipped work clearly.
- Update it as execution progresses.

## Execution phase

### Startup

1. Re-read all managed documents; trust them over chat memory.
2. Cross-check feature IDs, acceptance criteria, architecture references, and todo items.
3. If the documents disagree, describe the inconsistency and ask the user before coding.
4. Summarize the next confirmed, unimplemented feature.
5. Ask the user to confirm that feature or select another one before editing code.
6. Treat requirements as read-only unless the user explicitly confirms a change in the current conversation.
7. Change the framework document only for meaningful architecture updates.
8. Use the todo document as the live progress tracker.

### Per-feature loop

For one confirmed feature at a time:

1. Copy its acceptance criteria exactly from the requirements document.
2. Break the feature into small tasks in the todo document.
3. Implement the smallest coherent slice.
4. Run targeted local tests or checks.
5. Independently verify the completed feature.
6. If verification fails, record the failure, make the smallest root-cause fix, rerun checks, and verify again.
7. If verification passes, commit only the feature's relevant changes.
8. Continue until the feature is committed or failure handling requires user input.

Do not implement multiple features in parallel.

## Independent verification

Verification is mandatory after implementing each feature and before committing it. Documentation-only, formatting-only, planning-only, and todo-only edits do not require this loop; report the checks run or explain why none were needed.

Use a read-only verification subagent when available. The verifier must not modify files. If the environment has no subagent capability, perform a separate verification pass and clearly disclose that limitation.

Give the verifier only:

- feature ID
- acceptance criteria verbatim
- relevant commands or checks
- user-facing entry points or sample inputs

Do not give it:

- changed-file lists or diffs unless required to run a check
- implementation notes or design rationale
- internal class names or reasoning traces
- unrelated project context

Require the verifier to report:

- `pass`, `fail`, or `partial`
- commands run
- observed versus expected behavior
- bugs, risks, and surprising side effects
- minimal reproduction steps for failures
- file and line references for guideline violations

The verification must explicitly check:

- **Simplicity**: minimum code, no speculative features, unused configurability, or premature abstraction.
- **Surgical scope**: every changed line traces to the feature; no drive-by refactors or unrelated edits.
- **Surfaced assumptions**: behavior-affecting uncertainty is documented or raised with the user.
- **Cleanup discipline**: artifacts orphaned by this feature are removed, while pre-existing dead code remains untouched.

Use this prompt:

```text
Verify feature <ID> against these acceptance criteria:

<acceptance criteria, verbatim>

You may read the repository and run these checks:

<commands>

Do not modify files. Exercise the feature from the user's point of view and avoid relying on implementation details.

Read `.cursor/skills/karpathy-guidelines/SKILL.md` if it exists, then review the changed code for:
- Simplicity: minimum code, no speculative scope or unused abstractions.
- Surgical scope: every changed line traces to this feature; no unrelated edits.
- Surfaced assumptions: non-obvious decisions are documented or raised as open questions.
- Cleanup: artifacts orphaned by this change are removed; pre-existing dead code is left alone.

Report pass/fail/partial, commands run, observed versus expected behavior, bugs or risks, minimal failure reproduction steps, and guideline violations with file and line references. Treat clear guideline violations as fail or partial even if behavior is correct.
```

## Scoped commits

Invoking this skill authorizes an incremental commit after each feature passes verification. It does not authorize unrelated changes or unsafe Git operations.

Before committing:

1. Inspect `git status`, `git diff`, and `git diff --staged`.
2. Stage only the verified feature and necessary managed-document updates.
3. Leave unrelated user changes unstaged unless explicitly asked to include them.
4. Exclude secrets, credentials, `.env` files, caches, build artifacts, and local-only files.
5. Use a concise message, preferably `<feature-id>: <imperative summary>`.
6. After committing, update the todo document if needed.

Never:

- bypass hooks with `--no-verify`
- amend a commit not created in the current session
- amend a pushed commit
- force-push
- hard-reset
- switch branches without user confirmation
- stage unrelated changes blindly

## Failure handling

When verification fails:

1. Do not commit.
2. Summarize the symptom, failing check, and likely scope.
3. Record the failing check in the todo document.
4. Fix the smallest issue that plausibly addresses the root cause.
5. Rerun local checks and independent verification.
6. After two failed fix attempts for the same likely root cause, stop and ask the user how to proceed.

When requirements are wrong or incomplete:

1. Stop implementation.
2. Ask the user for clarification.
3. Restate the proposed requirement change.
4. Update requirements only after explicit confirmation.
5. Resume execution only after requirements are confirmed.

## Boundaries

This skill does not automatically:

- choose or change branch strategy
- create or switch branches
- run long-lived servers or watchers
- edit requirements without explicit confirmation
- commit unrelated user changes
- resolve ambiguous product behavior by assumption
