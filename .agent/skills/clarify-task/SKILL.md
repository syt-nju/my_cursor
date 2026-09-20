---
name: clarify-task
description: Inspects relevant repository structure and documentation, then clarifies material coding-task ambiguities through repository-aware questions before planning or implementation. Use only when explicitly invoked with /clarify-task.
disable-model-invocation: true
---

# Clarify Task

Before doing any planning or coding work on the task:

## 1. Inspect the repository first

Perform a brief, read-only reconnaissance:

- Inspect the top-level structure and the subtree related to the request.
- Read relevant `README` files, project docs, manifests/configuration, and user-mentioned files.
- Check nearby interfaces, tests, or existing implementations when useful.
- Stop once the relevant components and constraints are understood. Skip generated assets, datasets, vendored code, and unrelated directories.
- Answer repository-discoverable questions yourself; do not send them to the user.

## 2. Ask repository-aware questions

Use the question tool to ask 1-4 multiple-choice questions in one batch (normally 2-4):

- Ask only about ambiguities that materially affect the result and cannot be resolved from the repository.
- Refer to concrete existing modules, patterns, or constraints when they make a question clearer.
- Offer realistic choices and put the recommended default first when appropriate.
- Focus on relevant topics such as scope, behavior, data flow, integrations, compatibility, edge cases, or UI/UX.
- Do not ask generic checklist questions or force irrelevant topics.

If the repository and request already determine the requirements, skip questions and proceed to the restatement.

## 3. Restate the requirements

After the user answers, summarize the agreed scope, expected behavior, constraints, and acceptance criteria. If a material ambiguity remains, perform another focused repository check before asking a follow-up.

## 4. Confirm before proceeding

Only after the requirements are clear, ask whether the user wants to proceed with planning or implementation. Do not edit code or begin implementation until the user confirms.
