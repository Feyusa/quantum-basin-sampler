# Local emulators and automated scaling

The original backend was `QutipBackendV2`. The local changes add Pasqal `SVBackend` and `MPSBackend`, both tested with emulator version 2.9.1. No cloud or QPU submission occurs in `scan` or `sweep`.

[Pasqal's emulator documentation](https://docs.pasqal.com/qpu-emulators/emulators/) describes state-vector sizes around 25–27 and cloud MPS sizes around 80. These are not laptop guarantees. Local MPS feasibility depends on entanglement, geometry, pulse duration, bond dimension and available memory. Remote emulators may be billed even though they consume no QPU hours. CEA-hosted work should use allocated local CPU/GPU resources for emulation; see [access routes](https://docs.pasqal.com/qpu-emulators/).

## Installation and one experiment

Use the existing environment for this checkout:

```bash
# From the repository root
source ../.venv/bin/activate
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg
qbasin scan --config configs/emulator_single.json --output results/single_sv
```

On a fresh CPU machine:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -e '.[emulators]'
```

Use the host's CUDA/PyTorch installation on a GPU machine. `gpu=true` selects GPU for SV; `num_gpus_to_use=1` selects one GPU for MPS. CPU defaults are explicit so a machine without a GPU can run the examples.

Change these fields in a **copy** of `emulator_single.json`:

```json
{
  "quantum_backend": "emu_mps",
  "backend_options": {
    "dt": 5,
    "precision": 1e-9,
    "max_bond_dim": 128,
    "num_gpus_to_use": 0
  },
  "geometries": [{"kind": "kagome", "n_atoms": 12, "spacing": 5.0}]
}
```

Keep the other fields. The backend choices are `qutip`, `emu_sv`, `emu_mps`. `dt` is in **ns**; physical frequencies in configs are MHz, converted to rad/µs. Unknown backend options raise errors. Custom interaction overrides and cutoffs are deliberately excluded from this physical comparison adapter: they could otherwise simulate a different Hamiltonian from the classical baseline.

Geometries: `kagome`, `triangular`, `square`, `chain`, `jittered_kagome`, `vacancy_kagome`, `amorphous`. Disorder parameters are passed to the existing factories. Supply a radius appropriate to each amorphous size: a fixed small disk can fail to pack larger N. Explicitly set geometry seeds to vary pulse/noise seeds without also changing disorder. Chain lengths beyond the proxy radius are emulator controls, not automatically hardware-ready arrays; to study them use an explicitly labelled mock-device experiment.

## Automated Cartesian sweeps

```bash
# Inspect the complete job plan, without evolving a state.
qbasin sweep --config configs/emulator_smoke.json \
  --output results/smoke --dry-run

# Execute all 12 smoke jobs (2 sizes × 2 geometries × 3 backends).
qbasin sweep --config configs/emulator_smoke.json --output results/smoke

# A selected job only: copy its ID from results/smoke/plan.csv.
qbasin sweep --config configs/emulator_smoke.json \
  --output results/smoke --only JOB_ID_FROM_PLAN

# Probe 12, 20 and 32 physical atoms on two geometries, with a 90-second job cap.
qbasin sweep --config configs/local_limit_probe.json --output results/limit_probe

# Independent SV CPU probe at N=9,12,16,20.
qbasin sweep --config configs/local_sv_probe.json --output results/sv_probe

# Plan 240 larger jobs first (10 sizes × 4 geometries × 2 settings × 3 seeds).
qbasin sweep --config configs/emulator_scaling.json \
  --output results/scaling --dry-run
qbasin sweep --config configs/emulator_scaling.json \
  --output results/scaling --limit 4
```

Sizes in these scans mean **physical atoms**, not signed-Ising logical spins. The large matrix includes N=100 to expose local MPS/profile limits. **In Pulser 1.9.1, `AnalogDevice` allows 80 atoms, and `ruby_proxy` uses that device even though its separate provisional envelope says 100.** Thus N=100 jobs under this profile are expected to fail device validation. Use `mock` with `require_ruby_proxy=false` only for explicitly non-hardware stress tests, or the actual deployed device for hardware work; it is not a claim that N=100 MPS is tractable. It runs a short 400 ns pulse for screening, not the full proposal timescale. Repeat selected points with the actual longer science pulse before interpreting capacity or sampling benefit.

Each job has its own subprocess and timeout. A failed, invalid-geometry, memory-guard or timed-out job has a log/status; successful jobs are not silently discarded. Rerunning the identical command skips completed jobs and retries incomplete/failed ones. Config, source and dependency fingerprints prevent accidental resumption into a changed experiment; use a new output directory after editing code or settings. `--limit` selects the first K jobs, not K additional unfinished jobs. `--only` supports manual selection. Use one driver per output directory; concurrent drivers are not supported.

```text
results/scaling/
  sweep_configuration.json
  sweep_manifest.json         # source hash, Python, package versions, platform, thread limits
  source_snapshot/             # exact qbasin source used to start the sweep
  plan.csv                    # complete matrix and stable job IDs
  status.csv                  # completed / failed / timeout and end-to-end wall time
  summary.csv                 # concatenated completed-job metrics
  kagome/N020/emu_mps/<job-id>/
    input.json
    status.json
    execution.log
    artifacts/
      configuration.json
      manifest.json           # end-to-end time and process peak RSS
      geometries/             # actual coordinates, not just geometry names
      runs/                   # raw counts, basins, options, seeds, atom order
      landscapes/             # only when exact analysis enabled and N permits
      summary.csv
      comparisons.csv
      plots/
```

Time limits bound run duration, not memory allocation. The state-vector guard measures **one** complex128 vector: `16*2**N` bytes; the solver may retain many vectors and allocate other objects. At N=20/24/25/27, one vector is 16/256/512/2048 MiB. Use scheduler memory limits on HPC and increase N gradually. No QPU-hour estimate should use emulator wall time.

## Accuracy before speed

```bash
python examples/validate_emulators.py --n 6 --geometry triangular \
  --output results/convergence_n6.csv
```

This compares dense final states/probabilities against QuTiP at dt=10,5,2 ns and MPS bond caps 8,32. Dense extraction is limited to N≤12. It handles QuTiP versus emulator tensor basis conventions explicitly, validated against sampling. In emulator 2.9.1, the inherited basis-label method does not describe the internal tensor occupation ordering; do not reuse it blindly to label tensors.

For larger N, increase bond caps (32→64→128→256), tighten truncation precision and halve dt on the **same** register/pulse. Compare energy, occupation, correlations, raw bitstrings and basin statistics across settings. At high N, empirical distribution distances contain shot noise and unobserved-support bias; use multiple seeds and observable confidence intervals, not just a raw TV threshold. In a six-atom pure-state problem, cap 8 can already represent the full state, so agreement with cap 32 alone is not evidence that cap 32 suffices at N=32.

Never extrapolate a successful short, weakly entangled run to a longer, strongly entangled protocol. Preserve all Rydberg tails when comparing to hardware. If introducing a cutoff later, measure its energy/distribution error independently.

## Statistical interpretation

For N above the exact-analysis cutoff, low-energy mass now uses a shared best observed basin energy across quantum and classical methods at that run point, explicitly labelled `shared_observed`. This is not a certified ground-state energy and not a fixed threshold across all pulse points or seeds. For comparisons across a whole campaign, recompute a common threshold from a separately established reference set.

The IID multinomial bootstrap is suppressed for persistent Metropolis and parallel-tempering chains: their outputs are correlated. Obtain independent chains or record ordered energy/overlap trajectories and use block bootstrap/effective sample sizes. Repeated cached classical rows within a legacy multi-pulse scan are reused references, not independent evidence. A common random seed across different emulator implementations does not imply identical samples.
