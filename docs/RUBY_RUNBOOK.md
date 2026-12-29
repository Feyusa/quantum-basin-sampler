# RUBY access runbook — reviewed 2026-09-11

**Status: local sequence generation and Qaptiva conversion work. Live RUBY execution has not been tested. Dense Gaussian signed-J models are not directly supported by the physical sequence builder.**

The public TGCC route is an authenticated Irène session, Pulser → pulser-myQLM → `qlmaas.qpus.PasqalQPU`, with asynchronous result retrieval. RUBY is a CEA-hosted 100-atom Orion Beta device, not a publicly selectable Pasqal Cloud QPU. See [TGCC's software-stack documentation](https://www-dcc.extra.cea.fr/tgcc-public/en/html/toc/QuantumSoftwareStack.html) and [Pasqal's device catalogue](https://docs.pasqal.com/qpu-emulators/qpus/).

## Prepare locally

The example assumes a virtual environment in ../.venv relative to the repository root.

```bash
# From the repository root
source ../.venv/bin/activate
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg
python -m unittest discover -s tests -v
qbasin scan --config configs/emulator_single.json --output results/before_ruby
python examples/ruby_stack_adapter.py pulser-json \
  --config configs/emulator_single.json --output results/preflight/sequence.json
python examples/ruby_stack_adapter.py qaptiva-job \
  --config configs/emulator_single.json --shots 100 \
  --output results/preflight/sequence.job
```

These commands consume no QPU time. A `.job` generated against `ruby_proxy` is a conversion test, not a certified hardware job.

## Once access is granted

1. Activate the project allocation and log in using the TGCC onboarding instructions. Obtain the actual login host, allocation identifier, supported Python/modules and Qaptiva credentials from TGCC. These account-specific values cannot be inferred from this repository. Do not put credentials into configs or Git.
2. Transfer the reviewed local source, configs and tests to the allocated project directory. Use the TGCC-provided environment; install optional dependencies in a project environment only if the host allows it. The local conversion was tested with Pulser 1.9.1, pulser-myQLM 0.8.3 and myQLM 1.13.6. Host versions take precedence and require repeating the tests.
3. Obtain the deployed **Pulser Device JSON** and approved register/layout workflow. Save the supplied descriptor as `ruby_device.json`. Confirm whether the device accepts free coordinates, global `rydberg_global` control, modulation, the requested durations, detunings, shots/job and measurement basis. The new example constructs directly on this Device, so Pulser checks its numerical limits. It does not assume that the proxy is RUBY. If TGCC supplies a different device-discovery API or a mandatory layout rather than JSON, adapt this input boundary with their example; do not invent the values.
4. Rebuild and serialize a small job against that descriptor:

   ```bash
   python examples/ruby_stack_adapter.py qaptiva-job \
     --config configs/emulator_single.json --device-json ruby_device.json \
     --shots 100 --output results/ruby_preflight/small.job
   ```

   Modulation defaults to enabled in this adapter. Use `--no-modulation` only when that matches the host-approved execution protocol. The local emulator configs default to **unmodulated** waveforms; for hardware comparison, emulate the rebuilt sequence with the same modulation convention using `run_local_sequence` below.

5. Emulate the actual hardware sequence locally on an allocated CPU/GPU compute node. Save its counts and compare against the proxy simulation before submission:

   ```python
   from pathlib import Path
   from pulser.devices import Device
   from qbasin.io import read_json, write_json
   from qbasin.geometry import build_geometry
   from qbasin.pulse import expand_pulse_grid, build_sequence
   from qbasin.quantum import run_local_sequence

   cfg = read_json(Path("configs/emulator_single.json"))
   geometry = build_geometry(cfg["geometries"][0])
   pulse = expand_pulse_grid(cfg["pulse_grid"])[0]
   device = Device.from_abstract_repr(Path("ruby_device.json").read_text())
   seq = build_sequence(geometry, pulse, device=device)
   result, elapsed, options = run_local_sequence(
       seq, backend="emu_sv", shots=1000, seed=7,
       backend_options={"gpu": False, "dt": 5, "with_modulation": True},
   )
   write_json(Path("results/ruby_preflight/emulated.json"), {
       "counts": result.final_bitstrings, "atom_order": result.atom_order,
       "wall_seconds": elapsed, "options": options,
   })
   ```

   Construct the classical reference using this device's interaction coefficient and the same coordinates/detuning; `IsingLandscape.from_geometry(..., device_profile="ruby_proxy")` is only correct if the deployed coefficient matches the proxy. For a calibrated/noisy model, retain the actual spatially varying coefficients and offsets.

6. Run a host-approved small calibration sequence to establish state-label order, bit endianness, readout errors and atom-loss encoding. A symmetric all-ground check alone does not identify ordering: include an asymmetric known pattern if the controls permit, or use the host's documented mapping. Preserve loss records; do not silently interpret lost atoms as excitations or round probabilities into invented integer shot counts.
7. Submit the small science job only after those checks:

   ```bash
   python examples/ruby_stack_adapter.py ruby \
     --config configs/emulator_single.json --device-json ruby_device.json \
     --shots 100 --output results/ruby_pilot/raw.result
   ```

   **This is the first command here that consumes hardware time.** The adapter uses `submit`, waits with `join` when available, and saves the raw result plus sequence and metadata. It requires `--device-json` and `--output` in `ruby` mode. Confirm the exported descriptor actually belongs to your allocation; a filename alone is not authentication of a device.

8. Inspect the raw result using the host-supported result tools. A production importer still needs the host's count/loss schema. Once decoded counts are verified, pass the logical/physical bitstrings in the correct order to `map_samples_to_basins` and use the same target landscape and descent rule as the emulation. Keep acquisition time, queue time, compilation time, usable shots and requested shots separate.
9. Increase shots and batch size gradually. The new `qbasin sweep` deliberately handles **local emulators only**; do not use it as a hardware submission loop. Build a hardware batch runner after TGCC confirms limits, result schemas, retries and accounting. The existing million-shot resource inventory is a proposal plan, not an instruction to submit it immediately.

## Remaining readiness gaps

- Live credentials, device/layout, modulation and result decoding are host-dependent.
- No measured RUBY SPAM/dephasing/loss model has been supplied.
- The science scan is still a native geometric repulsive Rydberg experiment.
- Arbitrary signed Gaussian-J compilation and decoded hardware basin analysis remain research work, described in [SIGNED_EMBEDDING.md](SIGNED_EMBEDDING.md).
