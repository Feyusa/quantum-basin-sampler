# Signed spin simulation guide

Stage B foundational implementation, 17 November 2026. This is the current operating guide. The broader [research assessment](SIMULATION_REDESIGN.md) remains the roadmap. Historical RUBY guides apply to the optional hardware pathway.

## What now runs

The main simulation operates directly on connected signed interaction graphs. It uses independent fixed-magnitude ±J bonds, zero longitudinal fields and a fixed |+>^N initial state. Square and triangular open-boundary patches, chains and explicit connected edge lists are supported. Coordinates and Rydberg embeddings are unnecessary for this model.

The Hamiltonian is H(t)=B(t) E(Z)-A(t) sum_i X_i, where E(s)=sum_i<j J_ij s_i s_j, s=2*n-1. Positive J favours opposite spins. A and B use linear interpolation between configured endpoints. Frequencies, blockade radii, device atom limits and pulse channels do not enter this path. With the example bond magnitude 1, energy is in units of J and time in hbar/J. Changing numeric bond magnitude rescales the Hamiltonian relative to the configured driver and duration; the code does not renormalize it automatically.

The solver stores the full state and applies midpoint second-order Strang splitting: half diagonal evolution, commuting one-spin X rotations, half diagonal evolution. The Hilbert-space representation is exact; the propagation has finite timestep error. Every task automatically repeats with twice as many steps and saves raw-configuration and basin probability TV differences. These diagnostics are not a certified error bound. Exact basin references do not make finite-step quantum dynamics mathematically exact.

## Running locally

```bash
# From the repository root
source ../.venv/bin/activate
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg
qbasin signed-validate --config configs/signed_small.json
qbasin signed-plan --config configs/signed_small.json --output results/my_signed_run
qbasin signed-run --config configs/signed_small.json --output results/my_signed_run
```

For a fresh environment install `python -m pip install -e .`. The scientific dependencies are NumPy, SciPy and Matplotlib; Pulser is optional. Legacy Rydberg scans require `python -m pip install -e '.[ruby]'`; Pasqal emulators require `.[emulators]`, Qaptiva conversion `.[qaptiva]`. Legacy commands, import paths and result files are preserved. `SignedIsing` is now defined in core/ising.py and remains importable from embedding.py.

The example runs 16 independent sign-disorder draws on a six-spin 2×3 square graph, with 256 samples per method. It compares quantum samples, uniform random configurations, Metropolis, simulated annealing and parallel tempering. Each graph is identical across these algorithms. Independent seeds need not yield distinct Hamiltonians in a small finite ensemble; repeated instances are valid independent draws, not guaranteed unique models.

Change rows/cols or use `{"kind":"triangular","rows":3,"cols":3,"J":1.0,"positive_probability":0.5}`. Open chain controls use `{"kind":"chain","n_spins":6}`. Explicit graphs require n_spins and an edges list; disconnected graphs, duplicate edges and self-edges are rejected. The seed in disorder_seeds controls bond signs. The root seed controls algorithm/measurement streams without changing those signs. There is no topology randomness in the provided deterministic graph generators. Random connected graph ensembles are a later extension.

Set all classical temperatures explicitly with `_J` suffixes. The runner converts at the legacy sampler boundary; legacy MHz APIs keep their original meaning. For example `temperature_J: 1.0` gives acceptance exp(-delta_energy/1.0). No implicit MHz temperature defaults are used for signed campaigns. The quantum initial state is intentionally fixed; initial-state randomization is deferred.

## Plateau basins and diagnostics

Equal-energy one-spin-connected configurations form components. A component with no strictly lower-energy exit is a minimum plateau. Each other component follows the exit with largest energy decrease; ties are resolved by smallest source-state integer and then smallest destination-state integer. Components route recursively to a minimum plateau. The smallest state integer in that plateau is its stable label. This is a deterministic operational attraction partition, not a measured stochastic flow inside a plateau.

The policy ID is saved with each reference. The equal-energy tolerance is 1e-10 in model-energy units; a component whose energies drift beyond that tolerance through chained near-equalities is rejected. Tiny bond magnitudes on that tolerance scale are unsuitable without changing the analysis policy. No random coupling jitter is added.

Raw configurations, strict-descent endpoints and plateau labels remain separate outputs. Strict descent preserves the existing implementation, accepting negative-cost flips only, with its existing spin-index tie rule. A plateau-aware descent may take a flat path to a lower exit where strict descent would stop; hence endpoint counts can differ even beyond simple grouping of endpoints. The frustrated antiferromagnetic triangle test has six strict endpoints but one connected minimum plateau.

Saved overlap diagnostics cover raw bitstrings and canonical plateau representatives. Representative Hamming distances depend on the canonical label, not the geometry of the whole plateau. Original Hamming dendrogram APIs remain available unchanged. We do not interpret those distances as barriers. Global spin-inversion partners are retained separately; symmetry-paired counts and plateau-aware barrier branches are deferred to the improved-analysis phase.

## Outputs and interpretation

```text
results/my_signed_run/
  manifest.json               configuration, recursive source hash, package versions, units
  plan.json                   planned disorder seeds
  source_snapshot/            qbasin code captured by signed-plan
  summary.csv                 each instance and method; quality, coverage, generation costs
  disorder_summary.csv        means and percentile bootstrap across disorder instances
  paired_effects.csv          quantum-minus-classical paired instance effects
  discovery.csv               expected distinct plateaus in subsamples of recorded counts
  tasks/<disorder-seed>/
    status.json               running/completed/failed, elapsed time or failure
    instance.json             full J, h, edge list and convention
    reference.json            plateau representatives, minimum components, analysis timing
    reference.npz             energy table, component IDs, plateau basin labels, strict labels
    quantum_probabilities.npz coarse and timestep-refined probabilities
    quantum.json              raw sampled counts, exact-at-this-timestep basin masses, metrics
    <classical-method>.json    counts, explicit budgets, seeds and metrics
    <method>_overlaps.json     raw and representative overlap distributions
    summary.csv
    discovery.csv
```

Volumes can be recovered with `np.bincount(reference['labels'])`; the labels cover every state. Quantum basin probabilities sum amplitudes squared over those same labels, avoiding finite-shot error for the probability calculation. Count-based summaries still use the configured samples so methods share the same number of scored samples.

Low-energy means terminal plateau energy at or below exact E_min + N*low_energy_excess_per_spin. The default excess is 0.25 per spin. Every method uses the same threshold. Report both raw energy and basin energy: plateau descent is classical postprocessing, and its improvement should not be credited entirely to quantum propagation.

`discovery.csv` computes expected distinct plateaus under sampling without replacement from the recorded counts, using the hypergeometric no-hit probability. It is a sample-budget rarefaction diagnostic. It is not a chronological first-hit curve or time-to-discovery measurement: the existing persistent samplers do not preserve ordered chain histories. Mixing/ESS and true time-to-discovery require additional trajectory instrumentation. The current discovery curve counts all sampled minimum plateaus; use the quality columns alongside it to avoid rewarding only high-energy diversity.

Generation time and classical move-evaluation counts are recorded separately. Quantum generation_seconds covers coarse evolution, not the refined validation run or sampling; task wall time includes analysis and both evolutions. Exact reference timing is shared work, not repeated per-method physical cost. This implementation is a paired sample-count benchmark with explicit differing generation budgets, not a matched wall-time competition. No emulator timing is a quantum hardware speed estimate.

Bootstrap intervals resample complete disorder instances, including paired differences; they are conditional on the fixed protocol and recorded within-instance samples. They do not estimate missing rare basins or chain autocorrelation. With one disorder draw intervals are omitted. Bootstrap seed is fixed at 12345. Persistent-chain IID shot bootstrap is not used. The 16-instance example is a validation campaign, not evidence of scaling or universal superiority.

## TRUBA task isolation and resume

Run signed-plan serially before any array workers. It establishes the manifest and source snapshot without a quantum simulation. Each worker selects a disorder seed with `--only`; seed IDs need not equal array indices in other configs, so use a manifest lookup when they differ.

```bash
mkdir -p logs
qbasin signed-plan --config configs/signed_small.json --output results/truba_signed
# After verifying TRUBA account, partition, memory and environment:
sbatch --account=YOUR_ACCOUNT --partition=YOUR_PARTITION examples/hpc/signed_array.slurm
# Run once after all workers finish:
qbasin signed-aggregate --output results/truba_signed
```

The Slurm file is a portable template for seeds 0..15; no cluster submission was performed. It assumes an activated/available Python environment and submission from the repository root. Verify account, queue policy and environment propagation at TRUBA.

Only distinct tasks may run concurrently. A per-task lock prevents duplicate execution. A killed process may leave RUNNING.lock; verify that the worker is gone before deleting the stale lock and retrying. Completed tasks are skipped. Failed/interrupted tasks restart from the beginning; mid-evolution checkpoints are not implemented. Do not run multiple signed-plan processes or a serial campaign driver concurrently with array workers. Aggregation is a separate serial operation. Configuration, source or Python/NumPy/SciPy changes require a fresh output directory.

NPZ/reference outputs are considered complete only after a completed status record. A failure may leave partial files, which are overwritten on retry. The old geometric sweep retains its previous serial-only aggregation semantics; use the new isolated commands for signed job arrays.

## Resource limits and next phases

Default exact basin cutoff is 12 spins, explicitly raisable to at most 16. Enumerating and labelling all states is exponential and may dominate the evolution; changing the driver does not remove that cost. The state solver has a configurable estimated working-array guard, not a whole-process RSS bound. Keep scheduler memory limits and profile before expanding. No N=24–96 run is implied by this implementation.

Implemented foundations: independent signed graphs, core model separation, plateau reference, fixed-state evolution, existing classical methods with unit conversion, explicit counts/costs, disorder averaging, deterministic task seeds and resume. Deferred: adaptive selection, hybrid escape optimizers, dephasing/rate controls, large-system MPS, plateau-aware barriers, symmetry-paired metrics, ordered-chain discovery/ESS and mid-evolution checkpointing. These follow the approved research priorities after the baseline is informative on harder instances.
