# Physics framework and observable map

**Reference:** source inspected at 357a896cc5b9215cf0e8cbee64827ec72c95b625. This records existing definitions and separates proposed future observables. See [methodology](../METHODOLOGY.md) for the original benchmarking protocol.

## 1. Classical occupation Hamiltonian
In src/qbasin/landscape.py, IsingLandscape uses bitstrings x=(n_1,...,n_N) with n_i in {0,1}, qubit IDs q0,..., and

    E(x)/hbar = -delta sum_i n_i + sum_{i<j} V_ij n_i n_j,
    V_ij = C6 / |r_i-r_j|^6.

Here E/hbar is reported numerically in rad/us; energy_mhz=E/(2*pi*hbar). The factor 1/2 in the matrix expression avoids double counting. C6 is obtained from the selected Pulser device in from_geometry; interaction matrices may also be provided directly. The interaction graph retains every nonzero pair regardless of first-shell graph cutoff. Coordinates are micrometres (geometry.py).

Writing s_i=2 n_i-1 gives an Ising form with J_ij=V_ij/4, local fields h_i=-delta/2+sum_{j != i} V_ij/4, and a constant -N delta/2+sum_{i<j} V_ij/4. Global spin-flip symmetry does not generally hold.

The configuration graph is the N-dimensional hypercube: each edge flips one occupation. For n_i -> 1-n_i,

    Delta_i(x) = (1-2 n_i) * (-delta + sum_j V_ij n_j).

Source: flip_costs. A weak one-flip local minimum has every Delta_i is at least -1e-10 in the code's angular units; exact strict inequalities define strict minima. Ground states minimize over all 2^N configurations. Near-degenerate minima are tolerance-dependent. The multiset of Delta_i at a minimum is a useful **proposed classical local excitation diagnostic**; the code calculates flip costs but does not currently export a dedicated spectrum. It is not the quantum eigenenergy spectrum.

## 2. Basin definition and volume
landscape.descend chooses the most negative flip cost (steepest, first array index on ties), or random_improving among costs strictly below -tolerance. It never moves across a flat plateau. For deterministic steepest descent define b(x)=terminal minimum, B_a={x:b(x)=a}. basins.exact_basin_partition enumerates every state and assigns it to a minimum. V_a=|B_a|/2^N is the exact uniform-initial-state basin fraction.
For raw sampler counts c(x), basin probabilities are empirical p_a=sum_{x in B_a} c(x)/sum_x c(x). They are not intrinsic basin volumes except under uniform sampling in its large-sample limit. map_samples_to_basins evaluates each unique sampled bitstring once and preserves count multiplicity. In random_improving mode this is a seed-specific mapping, not an independently randomized descent per shot; separate seeds may yield different maps across methods. For a common partition use steepest. A future stochastic-basin analysis must define assignment probabilities, not assume a hard partition.

## 3. Energy and Hamming hierarchies
Define h(a,b)=min over one-flip paths gamma from a to b of max_{x in gamma} E(x). This is a symmetric minimax connection height, not an activation energy. Activation above minimum a is h(a,b)-E(a); the reverse generally differs. hierarchy.exact_barrier_merge_tree floods the entire hypercube by increasing energy and records component merges containing minima. JSON saddle energy is in MHz; the two barrier fields subtract the lowest and highest minimum energies among the merged minima, not necessarily a selected pair of minima. Equal-height merges can appear in arbitrary sequential order; treat tied heights as a common level, not physical ordering.
hierarchy.hamming_linkage performs unweighted average linkage on supported unique minima using d_H/N. Probabilities label leaves but do not weight clustering. Plot *_quantum_hierarchy.png displays this Hamming dendrogram, NOT the energy barrier tree. Barrier events are in landscapes/*.json. A dedicated disconnectivity visualization is a future educational target.

## 4. Overlap and statistical observables
For two independently drawn minima a,b with weights p_a,p_b,

    q(a,b) = (1/N) sum_i s_i(a) s_i(b) = 1 - 2 d_H(a,b)/N,
    P(q) = sum_{a,b} p_a p_b 1[q(a,b)=q].

basins.overlap_distribution includes equal draws by default and calculates exact probability mass conditional on the supplied weights (not infinite-shot ground truth). The overlap plot has x=q and y=probability mass; separate panels compare *post-descent* quantum and classical samples. A q=1 peak measures concentration, not directly ferromagnetism, glassiness or quantum coherence. Excluding same-state draws conditions on distinct minima and renormalizes P(q). Do not symmetrize without a demonstrated Hamiltonian symmetry.

| Observable | Code / artifact | Definition and interpretation |
|---|---|---|
| Minimum energy, mean, std | landscape.energy; metrics.summarize_basin_distribution; run JSON/summary.csv | E_min observed, weighted mean and weighted population standard deviation in MHz; distinguish best observed from exact ground. |
| Ground degeneracy, low-lying minima | screening.screen_landscapes | Uses np.isclose for ground degeneracy and a configurable energy window for low minima. State tolerance explicitly. |
| Exact count, volumes, coverage | basins.exact_basin_partition; basin_table; metrics | Total exact minima, count/2^N, observed unique reference minima / total known reference minima. Finite sample coverage is not volume. |
| Shannon entropy | metrics | -sum p log p, nats; normalized by log(observed support size), 0 if one basin. Different observed supports affect normalization. |
| Collision and effective basin count | metrics | P(q=1)=sum p^2, N_eff=1/sum p^2; inverse concentration (not number of distinct states). |
| Low-energy mass | metrics | sum p for E_a at or below E_ref+0.25 MHz by default. Without a reference uses observed best; do not compare independently defined thresholds. Screening exposes an adjustable window; runner uses default. |
| Mean Hamming, mean q, negative q mass | metrics | N(1-mean(q))/2; mean replica overlap; sum P(q negative). Not an order parameter without ensemble/size protocol. |
| Hamming hierarchy and pairwise relations | hierarchy; run JSON/plots | Unweighted average linkage of supported minima; pair records give distances, overlaps, energies and pair mass 2 p_a p_b for distinct pairs. |
| Exact barrier hierarchy | hierarchy; landscapes/*.json | Component merge energies and barriers above merged minimum extremes; meaningful only for declared move graph. |
| Distribution differences | metrics.compare_basin_distributions; comparisons.csv | JS **divergence** in bits (not its square-root distance), TV=1/2 sum abs(p-q), Hellinger=sqrt(1/2 sum (sqrt(p)-sqrt(q))^2), support Jaccard and cross-support mass. Difference is not advantage. |
| Scan plots | plotting.plot_scan_metrics | Effective basin count and low-energy probability vs sweep ns, grouped by hold time, Omega, detuning. Replicate means with sample SD (not standard error); quantum rows only. |
| Geometry descriptors | geometry.classify_geometry; geometry_taxonomy.csv | First-shell graph cutoff defaults to 1.2 times median nearest-neighbor spacing; degree, components, triangles, cycle rank E-N+C, bipartite, nearest-distance and first-shell 1/r^6 coefficient of variation. Not the configuration graph or full long-range interaction graph. |

Bootstrap: metrics.bootstrap_metric_intervals draws multinomial counts conditional on observed support. It does not capture missing support or disorder-to-disorder variation. Metropolis and parallel-tempering samples may be serially correlated; iid shot intervals are not a general valid autocorrelation treatment. Runner caches baseline samples by landscape, method, replicate across pulse points; do not mistake reused baseline data for new independent draws.

## 5. Quantum framework
pulse.build_sequence specifies global phase-zero Rydberg rise/sweep/hold/fall and ground-Rydberg measurement. In the standard corresponding occupation basis the intended model is H(t)/hbar=Omega(t)/2 sum_i sigma_i^x - delta(t) sum_i n_i + sum_{i<j} V_ij n_i n_j. This equation is the theoretical model to derive and check against the backend, including basis order, initial state, sign and units. Pulse controls in configs use MHz converted to rad/us, durations ns. blockade_ratio uses device blockade radius divided by median nearest-neighbor spacing.

For normalized |psi(t)> = sum_x a_x(t)|x>, configuration probability is |a_x|^2. A fixed deterministic classical basin partition defines projectors Pi_a=sum_{x in B_a}|x><x|, so P_a(t)=<psi(t)|Pi_a|psi(t)> and sum P_a=1. For a mixed state use Tr(rho Pi_a). If a stochastic assignment kernel is defined, replace Pi_a with effects M_a=sum_x w_a(x)|x><x| (not generally projectors). Define whether basin labels are those of the final Hamiltonian or instantaneous landscapes; do not mix them across time.

quantum.simulate_quantum_samples currently returns shot counts of final bitstrings and metadata only; experiment.run_experiment applies the same declared descent afterwards. Existing outputs are empirical terminal basin probability, not time-resolved quantum occupation, eigenstates, gaps, tunneling rates, coherence or a thermal distribution. Future time-resolved analysis needs explicit state extraction, a consistent basis mapping, solver and convergence checks, and appropriate controls. A population change alone cannot identify tunneling, interference, or a coherence mechanism.
