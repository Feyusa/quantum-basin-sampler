# QBasin research curriculum · v0.2 · 29 December 2026

Approved on 29 December 2026. Stage 1 begins with the antiferromagnetic triangle. This is the working index. [Audit and notation](AUDIT.md) · [Literature](LITERATURE.md) · [Decisions and experiments](SESSION.md). Earlier plans document engineering history. The physics question is how quantum evolution redistributes probability across a landscape, and which properties of that landscape explain the redistribution.

Each stage assumes the preceding demonstrated skills. Start with a prediction, work through the equations together, check independently, then explain a figure and a possible false inference. Record gaps and revisit them before moving on. A passing computer test cannot close a learning gate.

## 0 · Can we trust the measurement?

Trace seed 0 through the audit. Draw separate arrows for preparation, measurement and descent. Explain why a symmetric probability vector can yield asymmetric labels. Reconcile local and remote provenance. **Gate** — review the roadmap, choose the first graph and explain which of the three probabilities in the audit answers a ground-state measurement question.

## 1 · Energy, degeneracy and frustration

Use a triangle with all three couplings +1. Derive the flip cost by cancelling unchanged bonds. Enumerate eight configurations by hand. Mark strict and weak minima, the number of violated bonds and every zero-cost move. Predict the effect of reversing one bond before computing it. Distinguish frustration (incompatible bond preferences) from randomness. Build the cube of configurations and plot levels with multiplicities. Cross-check direct sums against occupation energies and every edge difference. **Gate** — reconstruct both spectra, explain the cycle sign test and show why a weak minimum alone gives no lifetime.

## 2 · What is a basin?

Compare the triangle with a ferromagnetic dimer, then the six-spin audit. Derive deterministic volumes and fractional absorption weights. Test inversion, site permutations and changes of spin coordinates. Count boundary edges and distinct neighbors separately. Raise an energy threshold by whole levels, compare component mergers against independent minimax path search and draw a disconnectivity graph. Rebuild one archived overlap panel and Hamming tree from counts. Read Becker and Karplus. **Gate** — recover volumes, directed barriers and overlap normalization, identify tied mergers and explain why the two trees answer different questions.

## 3 · Which classical differences survive disorder averaging?

At fixed graph and bond magnitude, enumerate the 128 sign assignments of the 2×3 patch. A spanning tree fixes five signs by site flips, leaving two independent cycle signs and four gauge classes before spatial symmetries. Derive this count. Compare repeated draws with exact class weights. Test whether inferred effects survive relabeling. Select a second small graph with inequivalent minima using classical criteria alone. Record coordination, boundary, number of cycles and frustrated fraction before comparing square and triangular patches. Plot per-instance distributions and paired effects with uncertainty. **Gate** — separate shot noise, correlated chain error and disorder variation, and reject observables with no dynamic range. Do not infer scaling from a single patch.

## 4 · What does a quantum measurement resolve?

Build the configuration-basis matrix and projectors. Derive the one-spin constant-driver solution from a localized initial state on paper and separately test the repository plus state. Use pure driver, pure diagonal and static mixed limits. Compare dense matrix exponentiation with the split solver and a time-dependent independent integrator. Track symmetry sectors, degeneracy and gaps to coupled states. Read Kadowaki and Nishimori and begin the five-spin reproduction. **Gate** — derive signs, units and normalization, recover the static limit and demonstrate convergence at three step sizes with error smaller than the physical contrast of interest.

## 5 · What mechanism changes occupation?

Complete the five-spin reproduction. Resolve degeneracy with the driver projected into the ground subspace. Compare instantaneous eigenstate weights, final raw weights and basin weights. For a fixed hard partition derive the boundary current from the Schrödinger equation. Vary duration and driver strength separately. Compare uniform starts, energy-matched distributions, single-flip thermal dynamics and a phase-removal intervention with fixed measurement times. Record that dephasing changes the dynamics too. **Gate** — state a falsifiable prediction distinguishing explanations, test it and describe what remains ambiguous. A small gap alone does not diagnose tunneling.

## 6 · Which geometry predicts redistribution?

Candidate test, pending earlier gates. Compare energy-only, energy plus volume, then boundary connectivity and local excitation predictors on held-out gauge classes and geometries. Separate symmetry partners from inequivalent basins. Include a null result as a valid outcome. Freeze primary endpoint, tie policy, size sequence, uncertainty target and split before looking at held-out dynamics. Use independent disorder units, paired contrasts, chain diagnostics and size-dependent boundary checks. **Gate** — quantify predictive improvement and sensitivity to partition, protocol and size. Restrict any scaling statement to tested ranges.

Use TRUBA only for a remaining precision or size question. Estimate per-task CPU time, peak memory, storage and sample count from a matched local pilot. Verify cluster environment and scheduler limits, smoke-test one seed, compare outputs, interrupt and resume a disposable test, then parallelize independent instances. Check missing and duplicate tasks before aggregation. Exact plateau enumeration defaults to 12 spins with a hard cap of 16 here. Larger systems require separately validated estimators.

## 7 · What can we defend?

Rebuild each figure from a clean snapshot. Map each claim to derivation, configuration, data, uncertainty, competing explanation and literature. Search for prior results again before claiming novelty. **Gate** — a reader can reproduce a central figure and state a condition that would overturn the interpretation. Decide together whether the evidence warrants a thesis claim or a revised question.
