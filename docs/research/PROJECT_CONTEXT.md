# Scientific context and active scope

## Objective
Study how disorder, frustration, landscape geometry and the quantum dynamics of neutral-atom occupation configurations influence basin accessibility and sampling. A difference in sampled distributions is not by itself quantum-mechanism evidence. Physical interpretation is primary; computational advantage is secondary.

The implemented baseline is a finite, two-dimensional Rydberg/Ising occupation model, with full pairwise inverse-sixth-power interactions and global detuning. The code maps terminal measured configurations to classical minima through a one-spin descent. We will first understand precisely this model; extensions must be proposed and justified explicitly.

## Current computational direction
Simulation first. Use exact local calculations and independent validation, then larger computations where justified. Preserve the RUBY-specific code and results for possible future use. Hardware-envelope restrictions should not be imposed on physics-driven simulations without a scientific reason; the current code has not yet completed this separation. A permissive device profile is not a proof of hardware feasibility or a scalable quantum solver.

TRUBA is the intended HPC environment; the audited Git snapshot does not contain a TRUBA job workflow. Add and validate a separate, reproducible HPC workflow when the research requirements are defined.

## Evidence and uncertainty
The existing curated nine- and twelve-atom experiments were originally verification/feasibility studies (see [verification](../VERIFICATION.md), [coarse scan](../N12_COARSE_SCAN.md)). Do not infer thermodynamic glassiness, quantum advantage, or a coherence-specific mechanism from them. Preserve their original scope and provenance.

## Pedagogical direction
Develop understanding from first principles, with derivations, manually solvable examples, exercises, guided literature reading, analytical/numerical reproductions, and a disciplined transition to ensemble statistics and larger systems. Develop the ability to independently explain and reproduce each observable before interpreting it on large systems.
