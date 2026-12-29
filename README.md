# Quantum Basin Sampler

We study how quantum evolution redistributes probability across the basins of disordered and frustrated spin systems. See the [research roadmap](docs/research/ROADMAP.md) and [observable guide](docs/research/AUDIT.md). The original RUBY proposal and Rydberg simulations remain available for reference.

## Current research direction

The primary pathway now simulates locally coupled random-sign ±J Ising graphs
on local machines and TRUBA. It groups connected minimum plateaus into basins,
retains strict-descent endpoint diagnostics, and compares fixed-state quantum
annealing with uniform, Metropolis, simulated-annealing and parallel-tempering
samples across independent disorder draws.

Start with the [signed simulation guide](docs/SIGNED_SIMULATION.md) for commands,
basin definitions, units, outputs and HPC task execution. The
[research assessment](docs/SIMULATION_REDESIGN.md) explains the scientific plan.
The first implementation covers the foundational small-system phases; larger
approximate simulations and advanced controls remain future work.

```bash
python -m pip install -e .
qbasin signed-validate --config configs/signed_small.json
qbasin signed-plan --config configs/signed_small.json --output results/signed_run
qbasin signed-run --config configs/signed_small.json --output results/signed_run
```

The signed path requires NumPy, SciPy and Matplotlib. Install `.[ruby]` for the
preserved Rydberg scan commands, or `.[emulators]` for Pasqal local emulators.

The RUBY workflows and earlier audit below remain available for historical
reproduction and optional future hardware studies. Their physical constraints
and Gaussian-model examples do not define the primary ±J simulation model.

## Local audit and RUBY preparation

The accepted-project audit adds local **Emu-SV / Emu-MPS**, resumable size/geometry/backend
sweeps, classical optimizations, and signed-Ising embedding diagnostics.
Start with [the research audit](docs/RESEARCH_AUDIT.md),
[emulator commands](docs/RUNNING_EMULATORS.md),
[the RUBY runbook](docs/RUBY_RUNBOOK.md), and
[the dense Gaussian signed-J analysis](docs/SIGNED_EMBEDDING.md).

The physical scan still implements native repulsive geometric interactions.
The new signed-model tools are not a certified spatial compiler or a claim
that auxiliary spins preserve basin sampling dynamics.

```bash
python -m pip install -e '.[emulators]'
qbasin scan --config configs/emulator_single.json --output results/single_sv
qbasin sweep --config configs/emulator_smoke.json --output results/smoke
qbasin sweep --config configs/emulator_scaling.json --output results/scaling --dry-run
```

## Scientific question

Does controlled nonadiabatic Rydberg dynamics produce a reproducible
quality–diversity trade-off that differs from matched classical samplers?

A candidate sampling benefit requires better low-energy mass,
basin coverage, solution diversity, rare-basin discovery, or downstream
classical performance at a clearly stated resource budget.

## What is implemented

- Conservative `ruby_proxy`, Pulser `AnalogDevice`, and permissive
  `MockDevice` simulation profiles.
- Controlled rise–sweep–hold–freeze pulse protocol and Cartesian parameter
  scans over `Omega`, target detuning, sweep time, and hold time.
- Clean Kagome and triangular patches, a square-lattice negative control,
  vacancy defects, jittered Kagome bond disorder, and connected amorphous
  random-geometric arrays.
- Structural taxonomy: degree statistics, components, triangles, cycle rank,
  bipartiteness, and geometric/bond disorder.
- Exact Qutip sampling for small systems using Pulser's current
  `QutipBackendV2` API.
- Uniform-random, Metropolis, simulated-annealing, and parallel-tempering
  baselines with explicit energy-difference evaluation counts.
- Common one-spin descent for every method.
- Basin entropy, effective basin count, overlap, Hamming diversity,
  low-energy mass, coverage, and distribution distances.
- Hamming dendrograms for sampled basins.
- Exact enumeration, basin volumes, and one-spin minimax barrier merge trees
  for small landscapes.
- Exact pre-emulation landscape screening, independent run replicates, and
  multinomial finite-shot bootstrap intervals.
- Reproducible JSON/CSV/PNG experiment artifacts.
- Optional Pulser-to-myQLM/Qaptiva job conversion and a TGCC-gated RUBY
  submission example, plus a separate Qadence program-construction example.
- A proposal shot inventory and host-timing QPU-hour calculator.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
```

Pulser and exact state-vector emulation can be computationally expensive.  The
included quickstart uses nine atoms; larger proposal scans should be staged.

## Quickstart

Validate all provisional hardware assumptions:

```bash
qbasin validate --config configs/quickstart.json
```

Generate the geometry taxonomy without running a quantum simulation:

```bash
qbasin taxonomy \
  --config configs/proposal_scan.json \
  --output results/geometry_taxonomy.csv
```

Screen geometry/detuning pairs by exact basin and barrier structure before
spending time on quantum evolution:

```bash
qbasin screen \
  --config configs/proposal_scan.json \
  --output results/proposal_landscape_screen.csv
```

Run the small end-to-end experiment:

```bash
qbasin scan \
  --config configs/quickstart.json \
  --output results/quickstart
```

Run the verified 12-atom coarse scan:

```bash
qbasin scan \
  --config configs/n12_coarse_scan.json \
  --output results/n12_coarse_scan
```

Calculate the proposal resource inventory:

```bash
qbasin resources \
  --config configs/resource_budget.json \
  --output results/resource_budget.json
```

Important artifacts are:

- `summary.csv`: one row per quantum or classical method and pulse point;
- `comparisons.csv`: quantum-versus-baseline distances and paired metrics;
- `geometry_taxonomy.csv`: structural descriptors of every geometry;
- `runs/*.json`: complete counts, basin tables, metrics, and hierarchy;
- `landscapes/*.json`: exact small-system basin/barrier analysis;
- `plots/*`: overlap, hierarchy, and controlled-scan diagnostics.

A curated verified example and the exact proposal/disorder screening tables
are versioned under [`results/`](results/README.md). Large future scans remain
ignored by default and should be archived as release assets or research data.

The configured proposal scan is a replicated 2 x 2 x 3 x 2 factorial over
Rabi amplitude, final detuning, sweep duration, and hold duration. Across six
geometries and three run replicates it contains 432 ideal-emulator runs. Use
the exact screen first and run the quantum design in batches.

## Recommended staged workflow

1. Run the taxonomy and exact classical landscape analysis on many candidates.
2. Reject disconnected, hardware-incompatible, or trivially concentrated
   geometries before quantum emulation.
3. Use `quickstart.json` to test code changes.
4. Run a coarse quantum scan on shortlisted small geometries.
5. Refine only around reproducible quality–diversity crossovers.
6. Add noise/dephasing controls.
7. Replace the provisional `ruby_proxy` constraints with the deployed RUBY
   device description and execute the included Qaptiva adapter after access is
   granted.

## Interpretation rules

- Non-bipartiteness and positional disorder are candidate ingredients, not
  proof of glassiness.
- A large `collision_probability_p_q1` means sampling concentration.
- Jensen–Shannon distance establishes difference, not superiority.
- A quantum benefit must be stated relative to a named classical sampler and
  resource convention.
- Exact state enumeration is preferred over stochastic claims whenever the
  system is small enough.
- Do not symmetrize data unless the implemented Hamiltonian has the required
  global spin-flip symmetry.

See [Geometry taxonomy](docs/GEOMETRY_TAXONOMY.md),
[Methodology](docs/METHODOLOGY.md), and
[RUBY assumptions](docs/RUBY_ASSUMPTIONS.md) before interpreting results. The
[proposal plan](docs/PROPOSAL_PLAN.md) explains the Path D claim and the next
hardware-facing work packages; [verification](docs/VERIFICATION.md) records
what was actually executed locally.

The [hardware-stack adapter](docs/HARDWARE_STACK.md) documents the exact
Pulser -> pulser-myQLM/Qaptiva -> TGCC RUBY boundary and the separate Qadence
example. The [resource budget](docs/RESOURCE_BUDGET.md) records 1,042,000
planned science/control shots and leaves the final QPU-hour request pending
host-verified cycle and batch timings.

## Tests

```bash
python -m unittest discover -s tests -v
```
