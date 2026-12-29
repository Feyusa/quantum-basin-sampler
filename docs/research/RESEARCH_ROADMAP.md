# Staged roadmap (initial version, 2026-12-29)

Stage progression is evidence-driven, not a target number of simulations. Each stage opens with explicit prerequisites and a physical question, works through derivations and exercises, then validates calculations with independent small-system tests. Read and reproduce relevant papers within the relevant stage; verify primary-source bibliographic metadata and record a reproduction target and tolerance. TRUBA is optional until a concrete scaling question requires it.

| Stage | Content | Practical milestones and learning gate |
|---|---|---|
| 0 | Repository audit and definitions | Record base commit, actual Hamiltonian, graph/move rule, basin/plot pipeline, prior results and limits. Trace existing quickstart data, inspect tests, identify hardware constraints and missing time-resolved outputs. Initial audit complete; quantum backend and local-vs-remote reconciliation still pending. |
| 1 | Classical Hamiltonian and local landscape | Derive occupation energy, spin representation and flip cost. Enumerate 8 configurations in the existing equal-coupling three-spin example (test_landscape_basins.py). Explain global vs local minima, degeneracies, local flip costs and tolerance. Gate: reproduce energies and minima manually and independently. |
| 2 | Basin volume, barriers and geometry of configurations | Derive deterministic descent; enumerate basin volumes, replica overlap P(q) and entropy/collision measures. Calculate minimax barriers; draw both Hamming and energy hierarchies. Compare with actual quickstart JSON/PNG and discuss tie, plateau, threshold sensitivity. Gate: distinguish sampled probability, volume, distance and activation energy and reproduce a reference figure. |
| 3 | Disorder and physical geometry | Compare clean square, kagome, triangular, vacancy, jitter and amorphous models. Separate first-shell classification from long-range interactions; design matched disorder/size ensembles, study distributions, boundaries, degree, degeneracy and correlations. Reproduce relevant classical literature result; avoid glass-phase inference from screening labels. Gate: controlled ensemble and uncertainty design with reproducible seeds. |
| 4 | Quantum Hamiltonian and measurements | Derive time-dependent Rydberg Hamiltonian and basis conventions; one-/two-/few-spin exact diagonalization and time evolution. Analyze occupations, basin projector weights, eigenenergies, gaps, fluctuations and initial states. Reconcile exact values with Pulser shot outputs. Gate: normalization, Hermiticity, basis-order and limiting-case checks. Implement needed time-resolved or spectral outputs separately. |
| 5 | Basin-resolved quantum dynamics | Study rise/sweep/hold/fall controls, transitions, avoided crossings, wavefunction support and geometry dependence; compare a controlled quantum trajectory with appropriate rate/dephasing and classical baselines. Read and reproduce relevant dynamics research. Gate: distinguish coherence evidence from simple differences in distributions; verify solver convergence and baseline comparability. |
| 6 | Statistical physics and larger systems | Select physical hypotheses only after stages 1–5; use exploratory small instances, reserve independent held-out realizations, quantify uncertainty and finite-size sensitivity; add validated simulation-first/TRUBA workflow and run a small resource-estimated smoke job before scaling. Gate: evidence-backed physical findings with reproducible configurations and clear limits. |
| 7 | Synthesis | Compare actual findings with verified literature, record competing explanations, produce reproducible figures and claim-evidence table. Identify which open questions remain and select a next investigation. |

## Session structure
For each stage:
1. Establish definitions and why each quantity matters.
2. Derive relevant formulas step by step and work a simple example.
3. Solve a meaningful exercise, check reasoning, and correct assumptions.
4. Examine source code and independently validate one tiny calculation.
5. Interpret figures and demonstrate what cannot be inferred from them.
6. If necessary, reproduce a key paper result or design a larger simulation.
7. Record findings, unresolved questions and next gate.

## Stage 1 launch: existing triangle toy model
Use the explicit interaction matrix in tests/test_landscape_basins.py with every off-diagonal entry V=10 and detuning 4, in angular-frequency units. This is a teaching/validation case, not an experimental device geometry. Derive energy and local flip costs for every configuration, starting by hand before consulting the recorded audit. In Stage 2, independently reproduce the deterministic partition and barrier tree, then change one coupling or detuning to investigate symmetry breaking.

Pending choices: exact new research questions, preferred model extensions, future literature reproduction targets and HPC scale. Do not fix these prematurely.
