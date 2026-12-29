# QBasin active research workflow

**Scope:** simulation-first research and a progressive theoretical/numerical study of the physics and geometry of quantum basin sampling. The existing proposal, RUBY stack and reference results remain preserved. This is a change of research priority, not a claim of a new result.

## Start here

1. [Project context](PROJECT_CONTEXT.md) — objectives, active scope, and current state.
2. [Staged research roadmap](RESEARCH_ROADMAP.md) — dependencies, learning goals, exercises, reproduction targets and gates.
3. [Physics framework and observable map](PHYSICS_FRAMEWORK.md) — current definitions, units, algorithms and limits.
4. [Repository audit](REPOSITORY_AUDIT.md) — verified source snapshot, tests and open technical issues.
5. [Decision log](DECISION_LOG.md), [experiment log](EXPERIMENT_LOG.md), and [literature log](LITERATURE_REVIEW.md) — maintain only evidence-backed updates.
6. [Session handover](SESSION_HANDOVER_TEMPLATE.md) — continuity across research sessions and coding tasks.

## Working procedure
- Begin each stage with a concrete physics question, theory and a hand-solvable example; inspect relevant source and existing data; verify small calculations; choose literature reproductions when scientifically useful. Scale to larger simulations only when needed.
- Start new conversations by reading this index, the specific stage, and the latest handover. Record a commit SHA and check for changes. Do not rely on conversational memory for exact assumptions.
- Keep repository docs authoritative. Add concise project instructions in the discussion environment and reference the current repository docs; do not duplicate growing research logs in chats.
- Capture reproducible experiment configurations and raw outputs separately from prose. Keep curated references; avoid large or sensitive data in Git.
- Work incrementally. Do not merge consequential scientific or implementation changes until reviewed. A stage may be revised if evidence makes a path unproductive.

Next action: Stage 1 — derive classical energies, flip costs and minima using the repository's existing three-spin example. Stage 0's initial audit is recorded; the full simulation/modern repository reconciliation remains open.
