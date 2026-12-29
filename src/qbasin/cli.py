"""Command-line interface for validation, taxonomy and experiment scans."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from qbasin.experiment import run_experiment, validate_configuration
from qbasin.geometry import build_geometry, classify_geometry
from qbasin.io import read_json, write_csv, write_json
from qbasin.resources import calculate_resource_budget
from qbasin.screening import screen_landscapes


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="qbasin",
        description="Quantum/classical basin-sampling benchmarks",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    for command in ("signed-validate", "signed-plan", "signed-run"):
        signed = subparsers.add_parser(command, help="general signed-spin simulation")
        signed.add_argument("--config", type=Path, required=True)
        if command in {"signed-plan", "signed-run"}:
            signed.add_argument("--output", type=Path, required=True)
            signed.add_argument(
                "--only", type=int, help="one disorder seed for isolated task execution"
            )
    collect = subparsers.add_parser("signed-aggregate")
    collect.add_argument("--output", type=Path, required=True)

    validate = subparsers.add_parser(
        "validate", help="validate config and provisional RUBY constraints"
    )
    validate.add_argument("--config", type=Path, required=True)
    validate.add_argument("--output", type=Path, default=None)

    taxonomy = subparsers.add_parser(
        "taxonomy", help="classify configured geometry candidates"
    )
    taxonomy.add_argument("--config", type=Path, required=True)
    taxonomy.add_argument("--output", type=Path, required=True)

    screen = subparsers.add_parser(
        "screen", help="exactly screen small classical landscapes before emulation"
    )
    screen.add_argument("--config", type=Path, required=True)
    screen.add_argument("--output", type=Path, required=True)

    scan = subparsers.add_parser(
        "scan", help="run quantum scan, classical baselines and hierarchy analysis"
    )
    scan.add_argument("--config", type=Path, required=True)
    scan.add_argument("--output", type=Path, required=True)

    sweep = subparsers.add_parser(
        "sweep", help="resumable local N/geometry/backend matrix"
    )
    sweep.add_argument("--config", type=Path, required=True)
    sweep.add_argument("--output", type=Path, required=True)
    sweep.add_argument("--dry-run", action="store_true")
    sweep.add_argument("--limit", type=int)
    sweep.add_argument("--only", help="job ID from plan.csv")

    resources = subparsers.add_parser(
        "resources", help="calculate shot inventory and QPU-hour sensitivity"
    )
    resources.add_argument("--config", type=Path, required=True)
    resources.add_argument("--output", type=Path, default=None)
    return parser


def main(argv: list[str] | None = None) -> None:
    args = _build_parser().parse_args(argv)
    if args.command.startswith("signed-"):
        from qbasin.experiments.signed import aggregate, run_campaign, validate

        if args.command == "signed-validate":
            result = validate(read_json(args.config))
        elif args.command == "signed-plan":
            result = run_campaign(args.config, args.output, plan_only=True)
        elif args.command == "signed-run":
            result = run_campaign(args.config, args.output, only=args.only)
        else:
            result = aggregate(args.output)
        print(json.dumps(result, indent=2))
        return
    if args.command == "validate":
        report = validate_configuration(read_json(args.config))
        if args.output:
            write_json(args.output, report)
        print(json.dumps(report, indent=2, sort_keys=True))
        return
    if args.command == "taxonomy":
        config = read_json(args.config)
        rows = [
            classify_geometry(build_geometry(spec)).to_dict()
            for spec in config["geometries"]
        ]
        write_csv(args.output, rows)
        print(f"Wrote {len(rows)} geometry classifications to {args.output}")
        return
    if args.command == "screen":
        rows = screen_landscapes(read_json(args.config))
        write_csv(args.output, rows)
        print(f"Wrote {len(rows)} exact landscape screens to {args.output}")
        return
    if args.command == "scan":
        manifest = run_experiment(args.config, args.output)
        print(json.dumps(manifest, indent=2, sort_keys=True))
        return
    if args.command == "sweep":
        from qbasin.sweep import run_sweep

        print(
            json.dumps(
                run_sweep(
                    args.config,
                    args.output,
                    dry_run=args.dry_run,
                    limit=args.limit,
                    only=args.only,
                ),
                indent=2,
            )
        )
        return
    if args.command == "resources":
        budget = calculate_resource_budget(read_json(args.config))
        if args.output:
            write_json(args.output, budget)
        print(json.dumps(budget, indent=2, sort_keys=True))
        return
    raise AssertionError("unreachable command")


if __name__ == "__main__":
    main()
