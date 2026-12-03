---
name: karpathy-guidelines
description: Mandatory coding guidelines. Load and follow before any code is written, modified, refactored, or reviewed to clarify uncertainty, minimize implementation, keep changes surgical, and verify success.
license: MIT
---

# Karpathy Guidelines

Load and follow this skill before any code write, modification, refactor, or review. These rules are mandatory even when another workflow skill is active.

Keep the process proportional for trivial work, but do not skip clarification, minimal scope, surgical edits, or verification.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- Good defaults over knobs: don't add unrequested configurability, env vars, or flags to avoid a clean default decision.
- Prefer structural simplification over patching: reframe boundaries or data flow so special cases disappear, rather than stacking `if/else` branches or thin wrappers onto existing flows.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- Reuse the codebase's canonical helper for shared rules (config, validation, parsing, I/O); don't copy a near-duplicate elsewhere.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Verify in small slices.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Prove before/after behavior and outputs match, not just that unit tests are green"

For multi-file or non-trivial changes:
- Deliver and verify one small, working slice at a time; don't write hundreds of lines before running a check.
- State a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

For performance or numerical changes, back claims with concrete, reproducible before/after numbers and state their scope and caveats.

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.