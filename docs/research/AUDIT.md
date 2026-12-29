# Stage 0 · From spin configurations to published quantities

Local source at the baseline in [SESSION.md](SESSION.md). Equations below are derived from the implementation unless marked proposed. Run all commands from the repository root.

## Two workflows

**Signed simulation.** In configs/signed_small.json, seed 7 controls the campaign, while 0 through 15 generate bond signs. core/graphs.py sorts connected undirected edges, then independently chooses positive signs with probability 1/2. The open 2×3 square has seven edges. Site zero is the leftmost bit. For occupations nᵢ and spins sᵢ = 2nᵢ − 1,

$$E(s)=\sum_{i<j}J_{ij}s_i s_j+\sum_i h_i s_i.$$

Here h = 0. Positive J favors opposite spins. A cycle can satisfy every bond exactly when the product of preferred relative signs −sign(Jᵢⱼ) is +1, because every site spin occurs twice. Energies below use unit bond magnitude and times use ℏ/|J|. The code does not automatically rescale the driver or duration if the input magnitude changes.

**Conversion.** Expand (2nᵢ−1)(2nⱼ−1). The quadratic term gives V = 4J, linear terms give δᵢ = 2ΣⱼJᵢⱼ − 2hᵢ, and the constant is C = Σᵢ<ⱼJᵢⱼ − Σᵢhᵢ. Thus core/ising.py passes −δ·n + nᵀVn/2 to landscape.py and adds C back for absolute energies. The physical graph has N sites. The configuration graph has 2ᴺ vertices and N single-flip neighbors per vertex.

**Rydberg archive.** geometry.py, landscape.py, pulse.py, quantum.py and experiment.py use occupation interactions, detuning and a Pulser sequence with local backends. The legacy analysis converts angular frequencies by dividing by 2π to report MHz. Keep the device adapters, hardware.py and docs/RUBY_RUNBOOK.md isolated from signed simulations. results/quickstart_verified and results/n12_coarse_scan include JSON, CSV and plots. The proposal and disorder screen CSVs are historical. Local signed_stage_b_verified contains task arrays, counts, summary, paired effects and source snapshot. Its Python source matched src/qbasin in a recursive comparison excluding caches. The signed campaign does not automatically make the legacy plots.

## Classical observables

| Quantity | Calculation and visual reading | Interpretation and check |
|---|---|---|
| Levels and local spectrum | Enumerate E and histogram multiplicity versus energy. A flip changes only incident terms, so ΔᵢE = −2sᵢ(hᵢ + ΣⱼJᵢⱼsⱼ). Plot counts versus signed cost at a fixed configuration. | The global minimum is the least level. All costs positive gives a strict minimum, all nonnegative a weak one. Check reversed edge costs sum to zero. A zero mode permits a flat move. Local costs are distinct from many-body quantum gaps. |
| Descent endpoints | landscape.descend takes the most negative cost below −10⁻¹⁰, first site on ties by default. Map each start to its endpoint and color the configuration graph. | The stored strict_labels refer to strictly downhill moves. Endpoints can be weak minima. A flat route may still lead downhill. |
| Minimum plateaus | analysis/plateaus.py flood-fills equal-energy single-flip components within tolerance, rejecting excessive total spread. A terminal component has no downhill boundary edge. Otherwise minimize the tuple (energy change, source integer, destination integer) across its boundary and recurse. | The lowest integer names a component. Equal energy at disconnected vertices does not merge them. Integer ordering can break physical symmetries. Flat exploration is assumed free by this labeling convention. |
| Basin volume and accessibility | For label function D, count Vₐ = Σₓ 1[D(x)=a]. A uniform raw draw gives mass Vₐ/2ᴺ. Plot measured mass against that baseline with the diagonal marked. | Volumes sum to 2ᴺ. A large probability can arise from many initial configurations. Compare with raw probabilities and other tie rules. |
| Connectivity and barriers | Proposed signed analysis counts single-flip edges across hard basin boundaries. For minima a,b the first threshold connecting them is Sₐᵦ = min over paths of max E along the path. Activation from a costs Sₐᵦ−Eₐ. | Draw branches merging at S on the energy axis. Edge counts do not specify rates. Reverse barriers differ by the minima energy difference. Metastability requires dynamics and a time scale. |
| Legacy merge data | hierarchy.exact_barrier_merge_tree activates vertices by energy and unions neighbors. It uses individual local minima, reports MHz and subtracts extreme minimum energies of merged groups. | Equal-height mergers can be serialized arbitrarily. Group extrema are insufficient for every directed pair. Implement level batching and plateau leaves before signed use. |
| Replica overlap | basins.overlap_distribution gives q = 1−2d_H/N. Sum pₐpᵦ over ordered endpoint pairs at that q, including equal draws. Bars show mass, summing to one. | q = −1 indicates inversion, q = 1 identical endpoints. Mean distance is N(1−mean q)/2. Negative weight sums bars below zero. A single representative can obscure extended plateaus. |
| Hamming tree | hierarchy.hamming_linkage clusters sampled endpoints by average normalized Hamming distance. In *_quantum_hierarchy.png the vertical axis is distance, with probabilities annotated at leaves. | Heights describe similarity. No path energies enter. Rare missing leaves and arbitrary representatives change the picture. |

## Dynamics and measurement

simulation/statevector.py evolves a uniform plus product state. In the bit basis Hₓₓ = B(t)E(x) and Hₓᵧ = −A(t) for one flip, zero otherwise. Under standard Pauli Z, the signed spin operator here is −Z. With zero fields the pair signs are unchanged. For step d evaluate linear controls at the midpoint and apply

$$e^{-idBE/2}\prod_i[\cos(dA)I+i\sin(dA)X_i]e^{-idBE/2}.$$

The X rotations commute with one another. The diagonal and driver generally do not commute. Full-vector storage retains the basis exactly but leaves integration error. experiments/signed.py uses T = 2, A from 3 to 0, B from 0 to 1 and 80 steps. It compares 160 steps, stores both probability vectors and draws 256 samples from the **80-step** vector.

For amplitudes cₓ, pₓ = |cₓ|². For hard labels the projector Πₐ = Σ_{D(x)=a}|x⟩⟨x| gives Pₐ = Σ_{D(x)=a} pₓ. Proposed fractional assignments Kₓₐ instead give Pₐ = Σₓ pₓKₓₐ with nonnegative rows summing to one. These are diagonal measurement effects, generally not projectors. Both are classical processing of a computational-basis measurement. Neither describes a measured trajectory through the basin.

### Worked audit · seed 0

Signed edges in site order are 01−, 03+, 12+, 14+, 25−, 34−, 45−. Every bond can be satisfied. The only ground strings are 001111 and 110000 at −7. Eight strictly downhill endpoints reduce to two terminal components. Half of the 64 starting states fail the condition that flipping all spins before descent should invert the destination component.

| Question | Numerical answer |
|---|---:|
| Raw probability of measuring either ground string | 0.396384 |
| Probability of reaching ground energy after descent | 1 |
| Uniform starts assigned to 001111 | 42/64 |
| Evolved probability assigned to 001111 by current labels | 0.598102 |
| Same probability splitting equally across tied steepest edges recursively | 0.500000 |

Let F flip all spins. Pair energies are invariant and F commutes with each driver term. The initial state is F-even, so evolution preserves equality of raw probabilities for x and Fx. Only a symmetry-respecting assignment guarantees corresponding basin equality. Equal edge splitting respects inversion because every tied edge has an inverted counterpart. It is a sensitivity check, not a model of physical waiting times. **Open question** — do inequivalent minima retain a preference after this control?

## Reading statistics and figures

| Output | Meaning, visualization and limitation |
|---|---|
| Signed energy and counts | _metrics reports sample means of E(x)/N and E(D(x))/N. Show them side by side. The drop measures postprocessing. Count distinct raw strings, downhill endpoints and terminal components separately. All depend on shot budget. |
| Low-energy mass and coverage | For L = {a with Eₐ ≤ E₀ + 0.25N}, mass sums Pₐ over L. Coverage divides the number observed in L by its exact size. Plot both versus budget. Mass can saturate even if many minima are unseen. Legacy metrics use an absolute MHz window and exact or observed reference, so check the reference field. |
| Concentration | H = −Σp ln p in nats. Legacy normalized H divides by ln(observed support), returning zero for a singleton. Collision C₂ = Σp² = P(q=1), effective count 1/C₂, top mass max p. Compare rank plots with equal shot counts. Finite samples hide rare states. |
| Legacy energy summary and scan | metrics.py reports minimum observed energy, weighted mean and population standard deviation in MHz. plotting.py plots effective count and low-energy mass against sweep time in ns, grouped by hold and drive/detuning. Error bars are sample standard deviations across grouped rows, zero for one row. Changing detuning changes the landscape. |
| Distribution comparisons | On common labels TV = Σ|p−r|/2, Hellinger = ‖√p−√r‖₂/√2 and JS is the mean base-2 KL to (p+r)/2. Zero means identical. Jaccard divides support intersection by union. Cross-support mass weights shared labels by each distribution. Plot versus budget to expose sampling effects. |
| Discovery and uncertainty | At budget k, sum 1−choose(M−mₐ,k)/choose(M,k) over labels with counts mₐ in M draws. This is rarefaction without replacement. Ordering is gone. It cannot establish mixing. Signed aggregation bootstraps completed disorder seeds, including paired quantum minus classical differences. Inspect missing tasks, repeated classes and chain correlation before interpreting intervals. |
| Refinement | Plot raw and basin TV between successive grids. Coarse graining cannot increase TV by the triangle inequality. Small basin TV can hide raw errors. Neither refinement nor norm conservation certifies accuracy. |

classical.py provides uniform sampling, Metropolis, simulated annealing and parallel tempering. The signed wrapper compensates for the historical 2π temperature conversion. Equal sample counts do not equalize mixing, independent information or physical dynamics. For a static control use the exact Gibbs sum where feasible. For a dynamical comparison specify initial distribution, transition rule, clock, schedule and readout explicitly.
