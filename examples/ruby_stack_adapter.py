"""Minimal Pulser/Qadence/Qaptiva adapter demonstration.

Examples:

  python examples/ruby_stack_adapter.py pulser-json --output sequence.json
  python examples/ruby_stack_adapter.py qaptiva-job --output sequence.job
  python examples/ruby_stack_adapter.py qadence

The ``ruby`` command is intentionally usable only inside an authenticated TGCC
Irene/Qaptiva session. It can consume real QPU time.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from qbasin.geometry import build_geometry
from qbasin.hardware import (
    pulser_sequence,
    qadence_circuit,
    qaptiva_job_from_sequence,
    submit_ruby_sequence,
)
from qbasin.io import read_json
from qbasin.pulse import expand_pulse_grid


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "mode", choices=("pulser-json", "qaptiva-job", "qadence", "ruby")
    )
    parser.add_argument(
        "--config", type=Path, default=Path("configs/n12_coarse_scan.json")
    )
    parser.add_argument("--geometry-index", type=int, default=0)
    parser.add_argument("--pulse-index", type=int, default=0)
    parser.add_argument("--shots", type=int, default=100)
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--device-json", type=Path, help="Host-supplied live Pulser Device JSON"
    )
    parser.add_argument("--no-modulation", action="store_true")
    parser.add_argument("--ramp-steps", type=int, default=8)
    return parser


def main() -> None:
    args = _parser().parse_args()
    config = read_json(args.config)
    geometry = build_geometry(config["geometries"][args.geometry_index])
    pulse = expand_pulse_grid(config["pulse_grid"])[args.pulse_index]
    device = None
    if args.device_json:
        from pulser.devices import Device

        device = Device.from_abstract_repr(args.device_json.read_text())
    if args.mode == "ruby" and (device is None or args.output is None):
        raise SystemExit(
            "ruby requires --device-json from TGCC and --output for the raw result"
        )
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
    sequence = pulser_sequence(
        geometry,
        pulse,
        device_profile=str(config.get("device_profile", "ruby_proxy")),
        device=device,
    )

    if args.mode == "pulser-json":
        if args.output is None:
            raise SystemExit("pulser-json requires --output")
        args.output.write_text(sequence.to_abstract_repr(), encoding="utf-8")
        print(f"Wrote Pulser abstract representation to {args.output}")
        return

    if args.mode == "qaptiva-job":
        if args.output is None:
            raise SystemExit("qaptiva-job requires --output")
        job = qaptiva_job_from_sequence(
            sequence, shots=args.shots, modulation=not args.no_modulation
        )
        job.dump(str(args.output))
        print(
            f"Wrote Qaptiva job with {job.nbshots} shots and an analog schedule "
            f"to {args.output}"
        )
        return

    if args.mode == "qadence":
        circuit = qadence_circuit(geometry, pulse, ramp_steps=args.ramp_steps)
        print(
            f"Built Qadence circuit with {circuit.n_qubits} qubits using "
            f"{args.ramp_steps} midpoint segments per linear ramp."
        )
        return

    # Persist the submitted waveform and requested atom order before submission.
    from qbasin.io import write_json

    args.output.with_suffix(".sequence.json").write_text(sequence.to_abstract_repr())
    write_json(
        args.output.with_suffix(".metadata.json"),
        {
            "shots_requested": args.shots,
            "atom_order": list(sequence.register.qubit_ids),
            "modulation": not args.no_modulation,
            "device_json": str(args.device_json),
            "result_decoding": "Confirm bit order and loss encoding with TGCC before basin analysis",
        },
    )
    result = submit_ruby_sequence(
        sequence, shots=args.shots, modulation=not args.no_modulation
    )
    if hasattr(result, "dump"):
        result.dump(str(args.output))
    else:
        args.output.write_text(repr(result))
    print(f"Saved raw RUBY result to {args.output}")


if __name__ == "__main__":
    main()
