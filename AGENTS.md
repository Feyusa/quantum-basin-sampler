# QBasin research agent instructions

Read [the research workflow](docs/research/README.md), the current roadmap, the physics framework, and the repository audit before making scientific changes. Treat implementation and verified results at the current commit as authoritative; explicitly reconcile conflicts with documentation.

- Prioritize the physics and geometry of basin sampling over a computational-advantage claim. Keep optimization metrics as diagnostics.
- Preserve existing code, configurations, curated results and RUBY-related implementations. Work on focused branches; avoid overwriting existing user changes. Do not silently change Hamiltonians, conventions, basin definitions, data or results.
- Separate classical configuration moves, first-shell geometric graph, all-pair physical interactions, and quantum couplings.
- For observable changes, specify its equation, units, sampling distribution, algorithm, validation, plotting axes and interpretation limits.
- Label claims as established, code-verified, numerically observed, hypothetical, or unresolved. Verify external sources; never invent citations or imply novelty from incomplete searches.
- Validate against small exact/analytic systems, independent implementations and convergence checks before scaling. Do not treat equal samples as equal computational resources. Record seeds and uncertainty at the shot, replicate, and disorder-realization levels.
- Simulation-first: isolate hardware-specific assumptions in a dedicated implementation when needed, but do not remove them blindly. The present code still contains RUBY proxy constraints; use the audit to plan the separation. No QPU submissions or large HPC jobs without a justified question and agreed resource plan.
- Update only the relevant research documents, including a short handover for significant work. See the templates in docs/research. Code changes require tests; documentation-only changes must accurately report any verification performed.
