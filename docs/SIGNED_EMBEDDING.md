# Dense Gaussian signed-Ising targets and RUBY embedding

**The existing science scans do not implement your Gaussian-J Hamiltonian.** They implement the native repulsive Rydberg landscape. The new `embedding.py` provides signed-model algebra, gauge analysis, an exact abstract auxiliary-spin construction and a spatial-fit diagnostic. It deliberately does not claim a completed hardware compiler.

## Conventions and the physical restriction

Using your convention with each pair counted once,

$$
E(s)=\sum_{i<j}J_{ij}s_i s_j+\sum_i h_i s_i,\qquad s_i=2n_i-1.
$$

Positive J is antiferromagnetic; negative J is ferromagnetic. With a symmetric matrix, code uses '0.5*s@J@s + h@s'. If your sum was intended over both ordered indices, multiply the pair coefficients accordingly. The Gaussian generator draws the upper triangle independently, mirrors it and sets the diagonal to zero. It defaults to zero fields and `J/sqrt(N)` scaling, giving the usual extensive SK-type energy scale. These are explicit modelling choices; change the fields, mean, variance or normalization to match the proposal.

The native physical Hamiltonian is

$$
H/\hbar=\frac{\Omega(t)}2\sum_i X_i-\sum_i\Delta_i(t)n_i
 +\sum_{i<j}\frac{C_6}{r_{ij}^6}n_i n_j.
$$

Its static spin coefficients are

$$
J^{\rm phys}_{ij}=V_{ij}/4>0,\qquad
h_i^{\rm phys}=\frac14\sum_{j\ne i}V_{ij}-\Delta_i/2.
$$

Conversely, a target requires `V=4J`, `Delta_i=2*sum_j J_ij-2*h_i`, plus the energy constant `sum_i<j J_ij - sum_i h_i`. These identities are exhaustively tested. Global detuning fixes a correlated family of fields; even a zero-field target generally requires site-dependent compensation. The current builder declares only `rydberg_global`. Hardware availability of DMM/local offsets must be confirmed; knowing that Pulser supports a feature does not establish RUBY access to it.

Changing atom positions cannot make a positive C6 negative. Even a positive arbitrary matrix usually has no exact 2D distance realization: N points have roughly `2N-3` geometric degrees of freedom, while a dense target has `N(N-1)/2` independently specified pairs. Geometric frustration of repulsive atoms on triangles is real, but it is a different ensemble from independent Gaussian bond disorder. Weak long-range tails must remain in both the physical simulation and classical reference.

## First try a gauge transformation

Let `s_i=g_i*t_i` with `g_i=±1`; then `J'_ij=J_ij*g_i*g_j`, `h'_i=h_i*g_i`. This relabels states and preserves classical energy differences, Hamming distances and deterministic one-spin descent. A completely nonnegative gauge exists precisely when products of edge signs around all cycles are positive. The code checks this condition by propagating signs and detecting contradictions.

For an independent, zero-mean, fully connected Gaussian ensemble, the probability that all signs are gauge-equivalent to positive is `2**(N-1-N*(N-1)/2)`. Thus gauge relabelling almost never removes the need for a non-native encoding at appreciable N. The exact small-N gauge search instead minimizes the **number** of negative edges; it does not optimize geometry or robustness. It is capped at N=18 because it costs exponentially many gauge candidates.

A gauge also transforms the initial logical state. A physical all-ground initial state does not become the same logical all-ground state under a nontrivial gauge. Any claim about quantum dynamics must account for state preparation and decoding, even before adding auxiliary spins.

## What the new auxiliary construction actually proves

For a negative edge `J_ij=-K`, introduce an auxiliary spin `a` and replace its term by

$$
K s_i a+K a s_j.
$$

Since

$$
\min_{a=\pm1}K a(s_i+s_j)=-K s_i s_j-K,
$$

the minimized energy reproduces that edge up to a constant. Positive edges stay direct. The graph therefore uses `N_physical=N_logical+M_negative` spins after any gauge. Every physical spin coupling is nonnegative. `verify_auxiliary_graph` enumerates all physical states for small instances and checks every logical configuration, not merely the ground-state assignment.

**This is an algebraic graph construction, not a 2D atom placement.** It requires independent positive edges, zero nonedges and compensating detunings. A Rydberg array couples every pair. Even the simplest three-atom line has an endpoint tail equal to 1/64 of each adjacent interaction when the distances are R,R,2R. Many overlapping gadgets add further unintended couplings and routing constraints. The flags `fits_atom_count_only` and `hardware_ready=False` keep this distinction visible.

Most critically, minimizing auxiliary energies does not preserve the sampling problem:

- When `s_i=s_j`, the minimizing auxiliary state is unique; when `s_i=-s_j`, it is twofold degenerate. Summing over auxiliaries produces a logical-state-dependent entropic bias.
- At finite temperature the effective edge free energy is `-T*log[2*cosh(K*(s_i+s_j)/T)]`, not simply the target edge energy plus a state-independent constant.
- Physical one-spin descent and logical one-spin descent need not agree. The number of minima, basin volumes, saddle heights and escape paths can change.
- A transverse field acts on the auxiliaries as well. Adiabatic gaps and nonadiabatic dynamics are not preserved by the static minimization identity.

For this project, compare three objects separately: the original logical target, the exact abstract gadget Hamiltonian, and the realizable full-tail physical Hamiltonian. Decode physical samples first, score **original logical energies**, then perform the same logical descent as the classical baseline. Report auxiliary defects, loss, discarded shots, decoded bias and embedding error separately. A ground-state-preserving reduction alone is insufficient evidence of faithful basin sampling.

## Running the signed model tools

```bash
python examples/signed_embedding.py --n 8 --seed 7 \
  --output results/signed/n8_seed7.json
```

For your actual instance, supply JSON `{ "J": [[...], ...], "h": [...] }`:

```bash
python examples/signed_embedding.py --input my_gaussian_instance.json \
  --output results/signed/my_instance.json
```

The output includes the original target, gauge, negative edges, physical graph, required detunings, offsets and exhaustive verification when physical N≤20. All coefficients use consistent angular-frequency units (rad/µs). To use the existing classical samplers on the logical target:

```python
from qbasin.embedding import SignedIsing
from qbasin.classical import simulated_annealing_samples
m = SignedIsing.gaussian(32, seed=7)
landscape, constant = m.occupation_model()
result = simulated_annealing_samples(landscape, n_samples=100, seed=19)
# E_target = landscape.energy(bitstring) + constant
```

The physical scan runner does not accept that arbitrary J as a pulse parameter; it still builds V from geometry. To assess a candidate graph's geometric error, call `fit_repulsive_geometry(encoding["interaction_rad_per_us"], c6=..., ...)` using the actual device C6. Its least-squares objective includes **all** pair interactions, including requested zeros. It reports residuals and final distance/radius constraints. Soft penalties, optimizer convergence and a low average residual do not certify the target energy ordering. Use multiple starts and exhaustive low-energy checks before considering a fitted geometry for hardware.

## How many logical spins fit in 100 atoms?

There is **no defensible universal maximum** without a specific encoding, actual routed geometry, available controls and an error criterion. Physical atom count is a necessary constraint, not the only one.

For the particular one-auxiliary-per-negative-edge construction, **before gauge optimization or geometric routing**, a zero-mean dense Gaussian matrix gives

$$
M_-\sim\mathrm{Binomial}(N(N-1)/2,1/2),\qquad
\mathbb{E}N_{\rm physical}=N+N(N-1)/4.
$$

| Logical N | Expected abstract atoms | Probability abstract count ≤100 |
|---:|---:|---:|
| 8 | 22 | approximately 1 |
| 12 | 45 | approximately 1 |
| 16 | 76 | 0.999997 |
| 17 | 85 | 0.9962 |
| 18 | 94.5 | 0.8340 |
| 19 | 104.5 | 0.2704 |
| 20 | 115 | 0.0176 |
| 24 | 162 | about 2.5e-14 |

These probabilities are calculated directly from the binomial model. The expected-count boundary is N=18, and a 95%-probability count-only boundary is N=17. **Neither is a RUBY spin-capacity prediction.** Gauges can improve the count; routing, crossings, separation, tails and detuning constraints can worsen it substantially. Other encodings have different overhead.

For one reproducible seed in this audit:

| Logical N | Ungauged abstract atoms | Minimum-negative gauge abstract atoms |
|---:|---:|---:|
| 8 | 23 | 16 |
| 12 | 47 | 34 |
| 16 | 88 | 53 |
| 18 | 107 | 69 |

The N=8, 16-physical-spin construction passes an exhaustive energy check across all 65,536 physical configurations. None of these graphs has been certified as a RUBY layout. Start with **4–8 logical spins as an experimental development target**, not a proved capacity; obtain real compiled counts and error measurements before planning a larger signed-instance campaign. If you instead retain native repulsive geometric problems, auxiliaries are unnecessary and the device atom budget applies directly, subject to layout/control limits.

## Reuse established work

[Nguyen et al., PRX Quantum 4, 010316 (2023)](https://arxiv.org/abs/2209.03965) provides reductions of arbitrary-connectivity optimization/QUBO problems to weighted unit-disk independent-set instances with at most quadratic overhead. It supports a route to optimization, not automatic preservation of the original sampling landscape.

[QuEra's UnitDiskMapping.jl](https://github.com/QuEraComputing/UnitDiskMapping.jl) implements related graph/QUBO reductions; its [examples](https://queracomputing.github.io/UnitDiskMapping.jl/dev/) are a better starting point than inventing crossing gadgets. A Julia-to-JSON bridge could export coordinates, weights and decoding maps into this Python project. That integration has not been installed or implemented here. Validate its convention, licensing, weighted-detuning requirements and full-tail errors against RUBY.

[Pasqal's QUBO tutorial](https://docs.pasqal.com/pulser/tutorials/qubo/) demonstrates numerical coordinate fitting for compatible couplings. Use that approach for the geometric fitting stage; it cannot generate negative C6. [Rydberg quantum wires](https://arxiv.org/abs/2109.03517) provide another primary reference for auxiliary-mediated graph connectivity.

Recommended development order: existing reduction library → explicit decoding schema → full-tail physical model → calibrated control constraints → exact small-instance energy/basin checks → MPS convergence → hardware pilot. Do not spend QPU hours until the encoding's scientific meaning has been established.
