# Reading and reproduction register · opened 2026-12-29

No paper result has yet been reproduced. Distinguish a conceptual transfer from agreement with published numerical data.

## Stage 2 · What determines the height of a branch?

Becker and Karplus, [The topology of multidimensional potential energy surfaces](https://cir.nii.ac.jp/crid/1363388845269776256) (1997). Bibliographic lead. Read the original construction before assigning figure numbers. Identify what plays the role of a path in a continuous surface and in our finite graph. Reconstruct a threshold tree on a small discrete example and compare all pair heights with minimax search. This is a transfer of method. It does not reproduce peptide kinetics.

## Stage 4 · What changes when the driver is transverse?

Kadowaki and Nishimori, [Quantum Annealing in the Transverse Ising Model](https://arxiv.org/abs/cond-mat/9804280) (1998). Abstract checked. Derive why each X connects Hamming neighbors and compare the paper’s schedules, initialization and objective with ours before selecting a numerical panel. Ask whether its success metric can distinguish two distributions with the same total ground weight.

## Stages 4–5 · Priority reproduction

Matsuda, Nishimori and Katzgraber, [Ground-state statistics from annealing algorithms: Quantum vs classical approaches](https://arxiv.org/pdf/0808.0365), §2. Checked the model, Eq. (1) and figure descriptions. Can energetically equivalent configurations be populated unequally? The paper studies a five-spin example with six ground configurations. Its slow transverse-field limit suppresses a pair. This is a statement about particular raw states and a protocol.

1. Transcribe Fig. 1 twice, independently. The paper writes −ΣJᵢⱼσᶻᵢσᶻⱼ, so reverse every bond sign for QBasin. Compare all 32 energies and recover Fig. 2 plus inversions exactly.
2. Reconstruct the schedule and units from the original equations. Project the driver into the six-state space and compare with full 32-dimensional eigenpairs near the endpoint. Follow symmetry sectors and use subspace projectors at degeneracies. Target Fig. 3.
3. Recreate the quantum panel of Fig. 4 with raw probabilities versus duration. Compare the same per-state or grouped quantities as the caption. Match the classical update rule before attempting its panel. Proposed numerical gate is absolute probability agreement below 10⁻⁶ between independent converged solvers. Compare published curves only to their digitization precision and document it first.
4. Then apply QBasin labels and check what information disappears. A discrepancy after grouping may be an observable change. Record raw and grouped results separately.

For follow-up, [Mandrà et al., Exponentially Biased Ground-State Sampling](https://arxiv.org/abs/1606.07146). Check the hardware and ensemble assumptions before comparing with unitary dynamics. No claim of generality or novelty follows from this shortlist.

## Stage 1 · Degeneracy and connectivity

Hartmann, [A new method for analyzing ground-state landscapes: ballistic search](https://arxiv.org/abs/cond-mat/9905128). Abstract reviewed. Ground-state clusters connected by zero-energy moves have prior literature. Separate their internal connectivity from the assignment of higher-energy states to them. Proposed extension for later screening: compare raw cluster weights with post-descent weights under changes of tie policy, at fixed Hamiltonian and state. First control for symmetry, degeneracy and energy. Novelty unresolved.
