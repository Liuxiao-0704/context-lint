"""Command line interface."""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .analyzer import analyze
from .report import render


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="context-lint",
        description="Lint AI agent instruction files for bloat, duplicates, contradictions.",
    )
    p.add_argument("paths", nargs="+", help="files or directories to scan")
    p.add_argument("-r", "--recursive", action="store_true",
                   help="recurse into directories")
    p.add_argument("--only-instructions", action="store_true",
                   help="when scanning a directory, only check known instruction filenames")
    p.add_argument("--budget", type=int, default=None,
                   help="max estimated tokens per file before flagging over_budget")
    p.add_argument("-f", "--format", choices=["table", "json", "md"], default="table",
                   help="output format (default: table)")
    p.add_argument("--strict", action="store_true",
                   help="exit 1 if any error-level finding exists")
    p.add_argument("-v", "--version", action="version", version=f"context-lint {__version__}")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    reports = analyze(
        args.paths,
        recursive=args.recursive,
        only_instructions=args.only_instructions,
        budget=args.budget,
    )
    sys.stdout.write(render(reports, args.format))
    sys.stdout.write("\n")
    if args.strict and any(r.count("error") for r in reports):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
