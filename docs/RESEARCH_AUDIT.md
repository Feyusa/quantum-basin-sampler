# Research and implementation audit — 2026-09-11

**The native geometric sampler is usable for local experiments and offline RUBY job preparation. It is not yet a validated RUBY implementation of the dense Gaussian signed-J model.** That distinction is the main finding of this audit.

Repository inspected: [Feyusa/quantum-basin-sampler](https://github.com/Feyusa/quantum-basin-sampler), cloned from commit `357a896cc5b9215cf0e8cbee64827ec72c95b625`. This report describes the local changes at audit time. No QPU or paid-cloud jobs were submitted.

Read the [RUBY runbook](RUBY_RUNBOOK.md), [emulator instructions](RUNNING_EMULATORS.md) and [signed embedding analysis](SIGNED_EMBEDDING.md) for complete commands and derivations.

## Findings and local changes

| Finding | Consequence | Change or disposition |
|---|---|---|
| Quantum execution used only QuTiP | Hard-coded N≤20; no MPS scaling route | Added local Emu-SV and Emu-MPS adapters, pinned emulator extras, CPU/GPU settings and recorded versions |
| Spin proposals computed the entire flip-cost vector | O(N²) work for a single proposed move | Compute only the selected row's field, O(N), preserving the random proposal/acceptance stream |
| Exact energies looped through Python bitstrings | Unnecessary overhead before basin/barrier analysis | Vectorized binary recurrence; exhaustive comparison with independently computed energies |
| Parallel-tempering budget included initial full energies as flip-cost evaluations | Inconsistent resource counter | Count proposals separately; record initial full-energy evaluations explicitly |
| Large-N low-energy thresholds depended on the sampler's own best result | A worse sampler could appear to have equally good low-energy mass | Use a shared pooled reference at each experiment point, explicitly labelled as observed rather than exact |
| Bootstrap could redefine its threshold when the best state vanished from a resample | Confidence intervals changed the estimand | Freeze the reference energy across bootstrap draws |
| Persistent-chain samples received IID multinomial confidence intervals | Understated uncertainty from correlations | Suppress those intervals for Metropolis/PT; block bootstrap and trajectory diagnostics remain future work |
| Classical landscape supported only scalar detuning | General signed Ising fields could not be represented consistently | Added vector detunings, explicit SignedIsing conversion and energy offsets |
| Global NumPy seed was changed by quantum execution | Simulation affected unrelated random experiments | Save/restore NumPy/Python/PyTorch RNG states; use subprocess isolation for sweeps |
| Atom-order assumptions were unchecked | Potential incorrect energy/basin scoring after ordering changes | Validate/reorder backend bitstrings; test an asymmetric register and a permuted returned order |
| Some invalid inputs were silently accepted | Fractional occupations, coincident atoms or nonfinite coefficients could corrupt results | Added targeted validation and immutable coefficient/coordinate copies |
| Large matrix scans lacked resumable per-job isolation | A failure could lose a campaign's summary/progress | Added stable job IDs, source/environment fingerprints, per-job logs/timeouts, completion status and aggregate CSVs |
| Geometry names could collide, and cache keys rounded detuning | Incorrect reuse or overwritten geometry artifacts | Hash coordinates/use exact float representation in landscape keys; reject duplicate geometry/baseline names within a legacy scan |
| RUBY submission constructed from a proxy and printed results only | No live-device validation or durable raw-result capture | Added host Device JSON input and raw-result/sequence/metadata export; RUBY mode requires these inputs |

The new sweep is deliberately local-only. The signed auxiliary construction and spatial fitter are labelled diagnostics. They do not silently substitute a different Hamiltonian or submit an unverified signed instance to hardware.

## Tests actually executed

The original test suite ran 22 tests with two optional skips. The expanded suite ran **37 tests: 36 passed, one optional Qadence test skipped**. The actual myQLM conversion test passed after installing the optional Qaptiva dependencies; no remote QPU handle was created.

Coverage includes:

- Every spin flip and every state energy for small random signed systems, including nonuniform fields.
- All-state descent checks: energy decreases and terminal states have no improving one-spin move.
- Exact Boltzmann comparisons for Metropolis and parallel tempering, not just returned sample counts.
- Analytic one-atom Rabi oscillations for SV/QuTiP and independent two-atom probabilities for all three backends.
- Asymmetric-register cross-backend sampling, seed reproducibility, restored RNG state, atom ordering, backend option and memory guards.
- Exhaustive auxiliary minimization for several signed instances and gauge choices, sign-cycle obstructions and gauge energy equivalence.
- Common quality thresholds, fixed bootstrap thresholds, deterministic matrix expansion, dry-run behavior, timeout recording and resume/provenance guards.
- Existing geometry taxonomy, exact basin/barrier, pulse, resource-budget and hardware-adapter regressions.

Evidence is preserved under [results/local_audit](../results/local_audit/). Each sweep includes the source snapshot and environment fingerprint used for those runs. Historical proposal result files were not overwritten.

These tests establish specific properties for the covered instances and installed versions. They do not establish that every pulse, noisy run, geometry or high-entanglement MPS trajectory is correct or that the software is maximally optimized.

## Measured performance

![CPU performance and convergence audit](../results/local_audit/audit_overview.png)

Before/after classical benchmarks use the same saved upstream source, coefficients, seeds, proposal budgets and one BLAS thread. Three repetitions were used for sampler medians; enumeration timing is a single measurement. All 12 sampler benchmark pairs produced identical seeded count dictionaries.

| N | Metropolis speedup | Simulated annealing speedup | Parallel tempering speedup |
|---:|---:|---:|---:|
| 12 | 1.52× | 1.54× | 1.49× |
| 64 | 1.65× | 1.69× | 1.63× |
| 128 | 1.98× | 2.01× | 1.94× |
| 256 | 3.58× | 3.68× | 3.45× |

At N=16, exact energy enumeration dropped from about 0.516 s to 0.00188 s (about 274× in this run). This does **not** mean basin partitioning/barrier construction becomes polynomial: both still enumerate exponentially many states and store significant Python structures. The speedups are measurements on this CPU, not hardware-independent guarantees.

Twelve end-to-end smoke jobs completed: N=3,6 × triangular/square × QuTiP/SV/MPS. They produced 60 method-summary rows, with consistent shot totals and common energy thresholds.

Six larger local MPS probes also completed, using 32 shots, dt=10 ns, bond cap 32, precision 1e-7 and a short 400 ns pulse:

| Physical N | Kagome end-to-end seconds | Triangular end-to-end seconds |
|---:|---:|---:|
| 12 | 17.7 | 24.4 |
| 20 | 45.3 | 38.2 |
| 32 | 62.2 | 53.4 |

Recorded worker peak RSS was approximately 368–385 MiB for these cases. Wall times include classical baselines, analysis, plots and process startup; some independent audit work ran concurrently. Use the per-method runtime field to distinguish emulation from total experiment cost. This is a feasibility probe, not a controlled performance competition or MPS-accuracy certification.

Additional state-vector probes completed at N=9,12,16 (about 3.1, 3.2 and 5.7 seconds end to end). **The N=20 SV job exceeded the 90-second cap.** A separate N=80 Kagome MPS probe also exceeded that cap. These two jobs are explicitly recorded as timeouts, with no fabricated summary rows. They establish runtime-budget boundaries on this CPU under these settings, not mathematical maximum sizes; no claim is made about untested intermediate sizes or GPU performance.

See [SV status](../results/local_audit/sv_limits/status.csv) and [N=80 MPS status](../results/local_audit/stress_n80/status.csv). The 80-atom probe used a bond cap of 32, so its failure cannot be remedied simply by claiming a larger advertised MPS atom count. Longer budgets, different hardware, ordering and independently validated approximation settings need measurement.

## Numerical convergence and an unresolved difference

For N=6 triangular geometry, the dense measurement distribution versus QuTiP had total-variation differences:

| Timestep | Emu-SV TV | Emu-MPS TV, cap 32 |
|---:|---:|---:|
| 10 ns | 0.002649 | 0.002649 |
| 5 ns | 0.000599 | 0.000599 |
| 2 ns | 0.0000515 | 0.0000515 |

These use state amplitudes, so there is no shot noise in these TV values. State norms remained approximately one. MPS caps 8 and 32 agree at N=6, where cap 8 can represent the whole state.

However, the phase-sensitive infidelity against QuTiP remained around **1.3e-4** rather than decreasing to zero. The audit does not establish the cause; waveform interpolation/time discretization and reference-solver conventions require further investigation. Agreement of measured probabilities does not prove identical state vectors. The supplied convergence script retains this discrepancy visibly. Before phase-sensitive or precision claims, refine the reference solver and compare identical sampled Hamiltonians on an aligned time grid.

## RUBY readiness

The existing public software route is appropriate for a native Rydberg experiment, but live device controls, register layouts, modulation, result ordering, losses and accounting must be confirmed at TGCC. Use the [step-by-step runbook](RUBY_RUNBOOK.md); credentials and the actual live descriptor are unavailable here.

One subtle limit: `ruby_proxy` delegates to Pulser 1.9.1 `AnalogDevice`, which allows **80 atoms**, while the separate provisional envelope records 100. `qbasin validate` reports that provisional envelope; actual sequence construction still enforces the selected Pulser device. Therefore a passing proxy report alone is insufficient hardware validation. Obtain the real device rather than changing the number 80 to 100 in a simulator constant.

The signed Gaussian model is a larger scientific gap: the original code implements native positive geometric couplings and correlated fields. Dense signed targets require a verified encoding plus decoding and an error analysis. Adding Emu-MPS does not solve that compilation problem.

## Recommended next work

1. **Choose the scientific claim.** Native geometric frustration/basin sampling can proceed toward hardware soon. Dense Gaussian spin-glass emulation should be treated as a separate encoding study until its fidelity is demonstrated. Keep both tracks if useful, with separate datasets and claims.
2. **Specify the ensemble precisely.** Fix Gaussian mean/variance, N normalization, field distribution, disorder seeds and the convention for counting edges. Use independent disorder instances; increasing pulse shots does not replace disorder averaging.
3. **Validate a 4–8 logical-spin embedding.** Reuse a documented unit-disk reduction where suitable; quantify energy-order, basin, entropic and full-tail errors. Confirm the required local detunings on RUBY before scaling it. Record actual physical atom counts and decoding defects.
4. **Strengthen the classical competition.** Profile compiled batched SA/PT kernels (Numba/C++), then consider cached local-field updates. Add PT round-trip diagnostics, energy/overlap autocorrelation, effective sample size, tuned temperature ladders and independent-chain confidence intervals. Benchmark gains against the exact same energy function and resource definitions. Do not drop long-range interactions for convenience without a quantified error budget.
5. **Bound postprocessing costs.** At high N, exact basins/barriers are unavailable. Avoid all-pairs basin tables and unbounded hierarchical plots; stream raw counts, cache deterministic descent paths and use sampled overlaps or bounded plot subsets when support grows. Preserve a clear distinction between sampled and exhaustive coverage.
6. **Use a held-out experiment design.** Tune pulse schedules and classical temperatures on one set of instances; evaluate the comparison on unseen instances/seeds at matched budgets. A Jensen–Shannon difference is a difference, not an advantage. Match quality, diversity, usable samples, compilation cost and inference/decoding cost explicitly.
7. **Calibrate and add noise.** After receiving RUBY data, independently fit readout/loss and dephasing effects, and test modulated pulses. Repeat classical/quantum comparison under the same physical Hamiltonian and separately under the intended logical Hamiltonian. Preserve raw physical records.
8. **Spend hardware time only after these screens.** Start with a small calibration/pilot batch; then use host-measured cycle time, rearrangement cost and batch overhead in `resources.py`. Do not infer QPU hours from coherent pulse length or emulator runtime.

For spin-glass intuition, positive antiferromagnetic bonds on triangles can frustrate ordering without random signs. Dense Gaussian bonds add quenched competing interactions with a different spectrum and basin structure. Finite arrays with a few minima or non-bipartite graphs are not by themselves evidence of a thermodynamic glass phase. The interesting experimental result would be a reproducible, controlled quality–diversity difference on a clearly stated ensemble, with classical baselines and embedding errors accounted for.
