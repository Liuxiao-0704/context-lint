"""Command line interface."""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .analyzer import analyze
from .config import load_config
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
    p.add_argument("--lang", choices=["zh", "en"], default="zh",
                   help="message language (default: zh)")
    p.add_argument("--no-config", action="store_true",
                   help="ignore .contextlintrc config files")
    p.add_argument("--strict", action="store_true",
                   help="exit 1 if any error-level finding exists")
    p.add_argument("-v", "--version", action="version", version=f"context-lint {__version__}")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    cfg = {} if args.no_config else load_config()
    budget = args.budget if args.budget is not None else cfg.get("budget")
    reports = analyze(
        args.paths,
        recursive=args.recursive,
        only_instructions=args.only_instructions,
        budget=budget,
        config=cfg,
    )
    sys.stdout.write(render(reports, args.format, args.lang))
    sys.stdout.write("\n")
    if args.strict and any(r.count("error") for r in reports):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
