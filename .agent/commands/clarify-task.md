# Clarify Task

Before doing any planning or coding work on the task I describe:

1. **Inspect the repository first (read-only and brief)**
   - Inspect the top-level structure and the subtree related to my request.
   - Read relevant `README` files, project docs, manifests/configuration, and any files I explicitly mention.
   - Check nearby interfaces, tests, or existing implementations when they can answer likely questions.
   - Stop once you understand the relevant components and constraints. Do not exhaustively scan generated assets, datasets, vendored code, or unrelated directories.
   - Resolve repository-discoverable facts yourself instead of asking me.

2. **Ask repository-aware clarifying questions**
   - Use the question tool to ask 1-4 multiple-choice questions in one batch (normally 2-4).
   - Ask only about ambiguities that materially affect the result and cannot be resolved from the repository.
   - Tailor choices to the existing code and docs; recommend a sensible default when appropriate.
   - Relevant topics may include scope, behavior, data flow, integrations, compatibility, edge cases, and UI/UX. Do not force irrelevant topics or invent questions to fill a quota.
   - If the repository and request already determine the requirements, skip questions and proceed to the restatement.

3. **Restate the requirements**
   - After I answer, summarize the agreed scope, expected behavior, constraints, and acceptance criteria.
   - If a material ambiguity remains, ask a focused follow-up after another brief repository check.

4. **Confirm before proceeding**
   - Only after the requirements are clear, ask whether I should proceed with planning or implementation.

Do not edit code or begin implementation until I confirm.
