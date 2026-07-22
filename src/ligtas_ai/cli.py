"""Command-line interface for setup verification, serving, and evaluation."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .benchmark import SUPPORTED_MODES, export_predictions
from .config import Settings
from .preflight import defense_preflight
from .service import LigtasService


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ligtas-ai")
    subcommands = parser.add_subparsers(dest="command")

    serve = subcommands.add_parser("serve", help="Run the local offline web application")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)

    subcommands.add_parser("index", help="Build the local index and print health metadata")
    subcommands.add_parser(
        "defense-check",
        help="Refuse defense startup until final evidence, models, results, and documents are ready",
    )

    benchmark = subcommands.add_parser("benchmark", help="Export research prediction JSONL")
    benchmark.add_argument("benchmark", type=Path)
    benchmark.add_argument("output", type=Path)
    benchmark.add_argument(
        "--modes",
        nargs="+",
        choices=SUPPORTED_MODES,
        default=list(SUPPORTED_MODES),
    )
    benchmark.add_argument(
        "--split",
        choices=("train", "dev", "test", "all"),
        default="dev",
        help="Export one split; test/all require an explicit choice (default: dev)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    command = args.command or "serve"
    if command == "serve":
        import uvicorn

        uvicorn.run(
            "ligtas_ai.api:app",
            host=getattr(args, "host", "127.0.0.1"),
            port=getattr(args, "port", 8000),
            access_log=False,
            log_level="warning",
        )
        return 0

    if command == "defense-check":
        errors = defense_preflight(Settings.from_env())
        if errors:
            print("Defense preflight blocked:")
            for error in errors:
                print(f"- {error}")
            return 2
        print("Defense preflight passed. Final evidence and evaluation artifacts are consistent.")
        return 0

    try:
        service = LigtasService(Settings.from_env())
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"ERROR: {exc}")
        return 2
    try:
        if command == "index":
            print(json.dumps(service.health().model_dump(), indent=2))
            return 0
        if command == "benchmark":
            rows = export_predictions(
                service,
                args.benchmark.resolve(),
                args.output.resolve(),
                modes=tuple(args.modes),
                split=args.split,
            )
            print(f"Wrote {rows} prediction rows to {args.output.resolve()}")
            return 0
    finally:
        service.close()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
