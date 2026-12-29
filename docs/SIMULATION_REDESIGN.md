# Simulation research assessment and implementation plan

Stage A assessment, 16 November 2026.

**Update, 17 November:** The proposed plateau policy, signed graphs, small exact studies, fixed initial state and priority order were approved. Stage B foundations are implemented; see [the current operating guide](SIGNED_SIMULATION.md). Statements below about awaiting agreement describe the original assessment. This is the entry point for the revised research direction. Earlier RUBY reports describe the preserved hardware pathway and historical results; their hardware limits and Gaussian-model recommendations do not govern the new study.

The recommended primary study is basin exploration in locally connected random-sign Ising systems, using a general transverse-field simulator and existing classical baselines. Simulation gives the control needed to establish the model and measurements before a hardware campaign. It does not establish quantum computational advantage: both the quantum simulation and the classical algorithms run on classical computers.

No scientific code is changed by this assessment. Stage B follows resolution of the basin-definition decision below. Existing uncommitted audit changes are preserved.

## Decisions and assumptions

The updated specification supersedes the earlier dense Gaussian target. Use E(s)=sum over edges J_ij s_i s_j + sum_i h_i s_i, s_i=±1. Each undirected edge is counted once, J_ij independently equals +J with probability p and -J otherwise. Positive J favours opposite spins; negative J favours equal spins. Initially use fixed magnitude, p=0.5, zero fields and J as the energy unit. These are proposed defaults, recorded explicitly in configurations rather than hidden assumptions.

Graphs and disorder are separate: save a graph seed for connectivity and a disorder seed for edge signs. Begin with open square and triangular patches with nearest-neighbour edges; a graph is sufficient, and coordinates can be optional labels. Later add connected sparse random graphs with bounded degree as a distinct ensemble. Define generation/rejection rules and boundary conditions, because conditioning on connectivity changes the random-graph ensemble. No geometric C6/r6 tails exist in this abstract model unless explicitly requested.

Proposed quantum baseline: H(t)=B(t) E(Z)-A(t) sum_i X_i, starting from |+>^N with a fixed transverse-field ramp. Here B is dimensionless, A and E have energy units, and time is measured in hbar/J. This initial state is the ground state of the driver for A>0. Hold B=1 for a separate quench study; do not combine annealing and random-state escape results into one claim. This proposal requires explicit acknowledgement before becoming the default science configuration.

Random computational-basis starts belong in an optional matched-start control, after the fixed protocol is established. A product-state preparation costs O(2^N) to allocate in a full-vector solver regardless of which product state is chosen; K independently evolved starts generally cost about K evolutions. Keep initial-state seeds separate from measurement seeds. A uniform random ensemble of all basis states is the maximally mixed state: closed unitary evolution leaves it maximally mixed, so its unconditional measurement distribution is uniform. Study conditional transitions from a given start, fixed-energy-window starts or selected basins if investigating escape; those answer different questions and need their selection bias documented. Haar-random states add substantial interpretation complexity without a clear baseline benefit.

### Essential decision about equal-energy plateaus

Fixed-magnitude ±J models have many exact zero-cost flips. Existing steepest descent accepts only negative-cost flips and stops at each terminal bitstring. Two such terminal strings may be joined by a flat, zero-energy path; counting them as separate physical valleys can inflate diversity. Adding tiny Gaussian jitter would change the requested model and is not an acceptable silent fix.

Two defensible operational definitions are:

1. **Strict-descent endpoints:** preserve current behaviour with fixed index-based tie breaking. Every endpoint is a separate algorithmic basin label. Report connected flat regions additionally, and call the result a descent partition, not necessarily distinct metastable valleys.
2. **Plateau-aware basins (recommended for small exact studies):** construct components of equal-energy one-spin-connected states. Components without a lower-energy exit are minimum plateaus. For every other component, choose a deterministic downhill exit (greatest energy decrease, followed by a saved lexicographic tie rule) and route it to a minimum plateau. This specifies a unique attraction partition and basin volume. Plateau traversal is a mathematical classification rule; its cost is not a physical dynamics model. Record this rule/version in all results.

Equal-energy states in different components must remain distinct. Barrier calculations need simultaneous handling of equal-energy levels and plateau labels. At larger N a sampled plateau search may be incomplete; label its results approximate or keep strict endpoints as the scalable baseline. Keep both label counts if useful. Do not silently change the old hardware descent API.

With h=0 there is also a global spin-inversion symmetry. Store raw bitstrings and report both raw and inversion-paired counts when exact symmetry is verified. Symmetry pairing and plateau grouping are different operations. In particular, a random-sign open chain has no frustrated cycles and can be gauge transformed to an unfrustrated chain: use it as a control rather than evidence of a complex spin glass. Frustration on a loop depends on the bond-sign pattern, not simply on whether the graph contains an odd cycle.

## Current code audit

| Module | Actual role | Reuse or change |
|---|---|---|
| geometry.py | Automatic lattice/disordered position generation and first-shell taxonomy | Preserve for Rydberg studies; add separate abstract graph generators |
| devices.py, pulse.py | RUBY proxy, AnalogDevice, spacing/radius/channel/duration constraints and MHz/ns pulse construction | Preserve unchanged as optional hardware model |
| quantum.py | QuTiP, Emu-SV, Emu-MPS; all build a Pulser geometric sequence; option allowlists deliberately exclude arbitrary interactions/initial states | Preserve; add general model evolution separately |
| embedding.py | SignedIsing algebra, Gaussian generator, gauge/gadget/spatial diagnostics | Extract the model into core with backward-compatible re-export; keep historical Gaussian and gadget APIs |
| landscape.py | General symmetric occupation couplings and scalar/vector fields; geometry factory; strict one-spin descent; exponential enumeration | Reuse algebra; isolate hardware imports and preserve existing API |
| classical.py | Uniform, Metropolis, SA, PT, explicit move counters | Reuse algorithms through a units-explicit adapter; avoid labelling dimensionless temperature MHz |
| basins.py | Weighted endpoint mapping and exact partition | Reuse strict mapping; add explicit plateau policy and cache partition per instance |
| hierarchy.py | Exact hypercube flooding and Hamming clustering | Preserve Hamming diagnostics; add plateau-aware level batching and branch coverage |
| metrics.py | Energies, entropy, overlap, distribution distances, bootstrap | Reuse dimensionless comparisons; add units-neutral energies and discovery/branch curves |
| experiment.py, screening.py | Geometry→physical landscape→Pulser dynamics→classical baselines→analysis | Preserve legacy command; create signed-instance orchestration |
| sweep.py | Geometric backend matrix, per-job process/log/timeout/resume, aggregate CSV | Reuse concepts; add per-task HPC output isolation and interrupted-evolution checkpoints |
| hardware.py, examples/ruby_stack_adapter.py, resources.py | Optional TGCC/Qaptiva conversion, submission and hardware accounting | Preserve; expose through explicit hardware pathway |
| plotting.py, io.py, cli.py | Plots, JSON/CSV and commands | Extend commands; retain legacy files and output schemas |

Dependencies are NumPy/SciPy/Matplotlib plus mandatory Pulser/pulser-simulation today. Emu-SV/MPS, Qaptiva and Qadence are extras. Package __init__ imports geometry/landscape/metrics; landscape imports the hardware selection module, though Pulser imports are delayed. A new scientific core should import without Pulser. Optional installation must be checked in a genuinely minimal environment, not inferred from lazy imports alone.

Hardware-only assumptions include mandatory coordinates, positive geometric couplings, calibrated frequency scales, blockade ratios, atom count/spacing/radius and pulse-channel constraints. Choosing a mock device relaxes validation but retains the Rydberg model; it is insufficient decoupling. Physical modelling choices include graph locality, sign distribution, fields, driver, initial state and noise. Computational constraints include exponential vectors/enumeration, solver tolerances, memory, trajectory counts and MPS truncation; retain these guards independently of hardware settings.

## Scientific assessment of simulation first

At this stage I expect simulation to be more productive for establishing the research question: it permits the requested signed interactions directly, exact small-instance basin references, wavefunction/occupation/energy/entanglement diagnostics, reproducible disorder and controlled dephasing. It avoids an embedding that changes the landscape while we are still defining its basins. This is a judgement about experimental control and interpretation, not a forecast of a stronger final result.

Hardware contributes direct physical behaviour, realistic preparation/readout limitations, and access to dynamics that may exceed classical simulators. We lose those tests and cannot replace a hardware speedup claim with emulator runtime. Simulations are constrained to classically accessible sizes/entanglement and may miss the regime where quantum dynamics becomes computationally difficult. A successful study can demonstrate sampling differences, a reproducible benefit relative to named heuristic baselines, or a mechanism consistent with coherence. None alone demonstrates superiority to all classical methods.

Define the target distribution before claiming accuracy. Uniform-initial-state descent yields a basin-volume distribution. Finite-temperature equilibrium followed by descent yields a different distribution. Unitary annealing generally targets neither. If the goal is exploration, measure useful coverage and complementarity without treating any one distribution as universal ground truth.

## Numerical methods and feasibility

For a transverse-field Ising model the classical energy is diagonal and each X_i connects one bit-flipped state. A matrix-free product costs O(N 2^N) after computing/storing the diagonal, independent of physical atom geometry. Storing dense Hamiltonians costs O(4^N) and is suitable only as a tiny reference. Explicit sparse storage has roughly (N+1)2^N nonzeros; it can exceed memory long before state storage does.

| Method | Useful regime | Scaling and qualification |
|---|---|---|
| Dense diagonalization/exponential | Tiny independent validation, roughly N≤10 initially | O(4^N) matrix storage; cubic-in-dimension eigensolver work |
| Matrix-free exponential action | Primary exact-vector reference, start N=6–16 then profile | O(2^N) state/diagonal plus working vectors; repeated H products; numerical tolerance and time-discretization errors remain |
| Second-order split operator | Larger-vector comparison for diagonal Ising + on-site X driver | O(N2^N) work per step, few vectors; halve dt to test Trotter/time errors |
| MPS with TDVP/TEBD | Chains/ladders and modest entanglement, then selected 2D graphs | State storage O(N chi²); typical local contraction costs involve chi³, MPO structure and evolution time; graph ordering and entanglement can make chi exponential |
| Quantum trajectories | Selected dephasing controls | Several pure-state evolutions; statistical error falls as trajectories^-1/2; multiply memory/runtime by concurrent trajectories |
| Density-matrix master equation | Tiny noise-reference cases | O(4^N) state storage before workspace |
| Classical rate equations | Incoherent mechanism control with stated rates | Full population vector still O(2^N); kinetic Monte Carlo avoids it at trajectory cost; rates must be physically justified |
| Path-integral/SSE Monte Carlo | Equilibrium questions on suitable stoquastic models | Useful later equilibrium control; not generally real-time unitary dynamics |

SciPy [expm_multiply](https://docs.scipy.org/doc/scipy/reference/generated/scipy.sparse.linalg.expm_multiply.html) computes exponential action for transposable linear operators and recommends traceA for such inputs. It uses an exponential-action algorithm; do not label it a Lanczos solver. A separate Lanczos/Krylov propagator is an option after validation. Piecewise-constant or midpoint approximations to time-dependent schedules need timestep convergence even when exponential action within a step is accurate. MPS methods must adapt/check bond dimensions as entanglement grows; [Dunnett and Chin](https://arxiv.org/abs/2007.13528) describe adaptive TDVP work. Existing Pasqal backends should remain validated against their supported Rydberg sequences; arbitrary-interaction support must be checked before adopting them for this new model.

One complex128 state requires 16*2^N bytes:

| N | One vector |
|---:|---:|
| 16 | 1 MiB |
| 20 | 16 MiB |
| 24 | 256 MiB |
| 28 | 4 GiB |
| 30 | 16 GiB |
| 32 | 64 GiB |
| 48 | 4 PiB |

These are lower bounds, not job memory requests. Workspace, diagonals, temporary indices, checkpoints and multiple initial states add memory. N=72/96 full vectors are infeasible targets here. Treat N=24–28 as conditional profiling candidates, not promises; larger runs require verified capacity or approximation. Exact landscape maps also store many Python objects, and current enumeration guards of 18/20 spins do not guarantee feasible barrier analysis for highly degenerate models. Start full reference studies at N≈6–12; pilot N=14–16 separately. No large simulation is necessary for the architecture change.

## Priorities for the five research directions

| Rank | Direction | Requirements and cost | Expected insight and timing |
|---:|---|---|---|
| 1 | Disorder averaging and scaling | Independent instance manifests, paired algorithms, nested uncertainty; many small runs first | Whether effects survive disorder; begin immediately after model validation, extend sizes gradually |
| 2 | Hierarchy-aware discovery | Approved basin policy, exact plateau/barrier reference, then branch metrics; exponential references | Whether added diversity reaches genuinely different valleys; foundational at small N |
| 3 | Mechanism controls | Dephasing and rate-control generators with conventions, convergence/trajectory studies; costly replicas | Whether coherence matters to observed behaviour; after noiseless baseline |
| 4 | Hybrid portfolios | Fixed-size Q/C/mixed portfolios and common downstream optimizer; additional repeated optimization | Whether samples provide useful complementary starts; after reliable basin measurements |
| 5 | Closed-loop graph/schedule selection | Train/validation/test instance split, selection objective and search logs; multiplicative search cost | Which structures/protocols yield robust quality/coverage improvements; after baseline and controls |

Begin selection with a small grid or random search. Bayesian optimization is justified only when each evaluation is costly and enough trials exist to fit it. Score a quality–coverage Pareto curve or coverage above a preregistered energy cutoff, not unrestricted entropy or lowest energy alone. Freeze the search and classical tuning before opening test instances. Optimizing graph structure answers a conditional discovery question and biases the ensemble: report both the unselected ensemble and selected family.

For portfolios fix K total starts for Q, C and mixed (for example K/2+K/2). Compare common downstream move-evaluation budgets and matched deduplication, including classical+classical mixtures as a diversity control. Ordinary deterministic descent is already our basin classifier; applying it again to an already descended minimum gives no improvement. Add a genuine escape procedure such as fixed-size block search or iterated local search for this study. Charge upstream samples, duplicate proposals and failed searches explicitly.

Dephasing is a priority dynamics control. Random fields/driver inhomogeneity test robustness but also change Hamiltonians; label them accordingly. Atom loss/readout errors mainly belong to the optional hardware track. Disappearance of a benefit with dephasing is evidence consistent with coherence contributing, not proof of computational advantage: dissipation also changes the dynamics and energy distribution.

## Updated experiment pipeline

| Stage | Inputs and methods | Outputs and validation | Cost and connection |
|---|---|---|---|
| 1. Instance generation | Graph specification, J,p,h, topology/sign seeds; signed edge sampling | Saved edge list, fields, coordinates if any, instance hash; connectedness, symmetry, no self-edges | O(N+edges) generation; feeds every algorithm on identical instance |
| 2. Exact reference | Instance, basin policy, energy/branch cutoffs; enumeration and plateau graph | Energy table, labels, volumes, minima/plateaus, barrier hierarchy; all assignments accounted for, monotone descent | Exponential; restricted small N; cache once per instance |
| 3. Protocol definition | Initial state, A/B schedule, units, time grid, solver budget | Protocol hash and declared task (anneal/quench/escape); driver-limit checks | Cheap setup; proposed fixed |+> main protocol |
| 4. Quantum propagation | Instance and protocol; matrix-free or split solver | Observables, final state or checkpoint, exact final probabilities at small N, sampled bitstrings | Exponential/approximate as above; norm, analytic/dense reference, dt and solver convergence |
| 5. Classical generation | Same instance, tuned-on-training SA/PT/Metropolis and random-descent controls | Counts, ordered chain diagnostics, moves, time and seeds | Polynomial per move, uncertain mixing; exact small-N Boltzmann and acceptance checks |
| 6. Common analysis | Raw configurations plus cached/reference basin policy | Raw diversity, endpoints, plateaus, low-energy mass/coverage, branch discovery, distances | O(samples × descent) or lookup; all counts conserved, fixed threshold shared |
| 7. Selection (optional) | Training instances and fixed metric; grid/random search | Chosen schedules/graph families, validation traces | Many repeated stages 1–6; disjoint test IDs verified |
| 8. Portfolio (optional) | Equal-size Q/C/mixed starts, common escape optimizer | Best final energy, basin/solution counts, improvement and budget curve | Repeated optimization; compare against diversity controls |
| 9. Mechanism (optional) | Fixed selected protocols, dephasing strengths/rates | Noise-response and conditional diagnostics | Density/trajectory cost; zero-noise limit, convergence, statistical intervals |
| 10. Aggregation | Per-instance paired metrics and run diagnostics | Disorder-averaged effects, instance scatter and size curves; exact/approximate labels | Bootstrap over instances, then appropriate within-instance repeats; never pool shots as independent disorder |

Measurement probabilities can be summed exactly over known basin labels at small N, avoiding sampling error entirely. Still generate controlled shot subsamples to compare discovery curves. Uniform coverage is not intrinsically desirable without a quality threshold. Keep thresholds such as excess energy per spin in units J fixed across compared algorithms; label observed references at larger N and avoid claiming total coverage without exhaustive knowledge.

Retain Hamming overlap and dendrograms as descriptive structure. Additional proposed primary metrics: number of minimum plateaus below a specified energy per spin versus samples; coverage fraction when reference is exhaustive; probability on those plateaus; and number of low-energy branches separated by a preregistered barrier threshold. Define branches as connected components of the sublevel state graph at an energy level, or explicitly specify a disconnectivity-tree cut. At large N paths provide upper bounds on minimax saddle energies, not certified barriers; distinguish estimated branches from exact ones. A quantum-only observed basin means undiscovered by named classical samplers under stated budgets, never inaccessible to classical computation.

## Architecture and implementation phases

Avoid a wholesale directory migration. Preserve all historical command names, imports, configs and result formats. Introduce only a small general-purpose path:

- `core/ising.py`: signed model, units/conventions and model→landscape conversion. Move SignedIsing here with a compatibility re-export from embedding.py; retain Gaussian generator for historical reproduction.
- `core/graphs.py`: connected graph validation, named graph families and independent ±J sign generation. Save actual instances, not only seeds.
- `simulation/statevector.py`: matrix-free Hamiltonian action, fixed initial-state construction, schedule and exponential/split evolution with explicit resource limits. No Pulser or scheduler imports.
- `experiments/signed.py`: units-neutral experiment/config/result orchestration; reuse existing sampling/analysis through explicit conversion adapters. Add `qbasin signed-validate`, `signed-run` and later `signed-plan`/`signed-task` commands while preserving `scan`.
- `analysis/plateaus.py`: approved exact plateau partition, deterministic routing and plateau-aware branches. Keep current strict basins and Hamming hierarchy intact.

The public shared model must never have to import a spatial fitter, device or embedding gadget. `landscape.py` can keep from_geometry but import its hardware dependency inside that factory. Keep legacy sampler frequency parameters for compatibility; expose units-neutral temperature/move options through a new boundary, retaining energy constants and converting all energies/temperatures consistently. Never relabel existing MHz columns as dimensionless energies.

Phase 1 delivers core model separation, ±J graph generation, minimal optional dependencies (NumPy/SciPy/Matplotlib core; Pulser hardware extra), independent exact-vector validation and compatibility tests. Phase 2 delivers the approved basin policy, small end-to-end signed benchmark, independent disorder replicates and fixed initial protocol. Phase 3 adds exact branch metrics, uncertainty and discovery curves. Phase 4 adds dephasing, portfolio tests, selection and converged larger methods in the ranked order above. Establish split-operator agreement before investing in GPUs or MPS. No advanced pathway is required for the first working signed benchmark.

Scientific validation gates: all-state energies/flip differences; graph/sign reproducibility and p=0/1 limits; known frustrated loop controls; plateau components with and without downhill exits; analytic one-/two-spin and dense exponential references; norm/unitarity and dt convergence; exact basin mass from probabilities vs repeated samples; classical detailed-balance/equilibrium checks; old hardware tests still passing. Record test evidence separately from newly generated scientific datasets.

## TRUBA execution and reproducibility

[TRUBA's GPU guide](https://docs.truba.gov.tr/2-temel_bilgiler/gpu.html) and [Slurm script guide](https://docs.truba.gov.tr/2-temel_bilgiler/slurm-betik-ozellik.html) identify the scheduler workflow. Their full pages returned fetch errors during this review; account-specific details and usable resources are unverified. Confirm allocation/account, partitions, CPU/GPU models and memory, walltime/array limits, CUDA/driver/Python/modules, filesystem quotas, scratch retention and container policy before submission. Do not copy a queue/GPU name from a historical tutorial into science defaults.

Parallelize independent disorder instances, algorithms, protocol settings and noise trajectories first. Use job arrays; [Slurm defines SLURM_ARRAY_TASK_ID](https://slurm.schedmd.com/job_array.html) for selecting a manifest task. Matrix-free vector operations can benefit from compiled multicore/GPU kernels; Python loops and PCIe transfers can negate gains. A single large state distributed across nodes needs a different communication-aware implementation and is deferred. Exact basin classification is not automatically GPU accelerated.

A root seed plus immutable instance/protocol/method/replicate/stream IDs determines child streams via SeedSequence or a stable hash. Job placement, retry order and Python hash randomization must not change the instance or stream. Store separate graph, disorder, initial-state and measurement seeds. Save actual couplings, ordering, schedule, numerical settings, source/package versions, precision, platform, resource request, timing and output checksum.

Suggested output: campaign manifest and split assignments; instances/<instance-hash>.json; tasks/<task-hash>/{config,status,counts,observables,metrics,log}; checkpoint files at task boundaries and optional wavefunction/time/RNG checkpoints. Write large arrays in NPZ or another explicit numerical format; use JSON for metadata and CSV for compact aggregation. Preserve chains or batch diagnostics for autocorrelation; counts alone cannot measure mixing. Cache exact references per instance and basin-policy version. Apply pruning/retention to wavefunctions, not blindly to raw scientific records.

The current sweep has shared CSV writers and fingerprints only top-level .py files. It must not be driven concurrently by a Slurm array. The new task runner should write isolated directories, recursively hash nested source modules, use atomic writes/completion markers and aggregate only after workers finish. Current sweep resume skips completed jobs and retries failures; it does not resume a half-evolved quantum state. A full evolution checkpoint includes time, state, schedule/solver version and RNG state for stochastic runs. Local tiny configs and HPC manifests use the same science engine; scheduler scripts remain outside it.

## Stage B decision gate

The key remaining decision is whether the primary small-system reference should identify strict-descent endpoints or plateau-aware basins. I recommend plateau-aware basins plus strict endpoints as a diagnostic. I also recommend the explicitly stated square/triangular ±J, h=0, fixed |+> annealing baseline; random basis starts remain a later conditional control. No new basin semantics or default quantum protocol has been implemented pending this discussion. After agreement, implement and test phases 1–2 first and keep this assessment as the single current roadmap.
