"""Output formatters: table (terminal), json, markdown."""

from __future__ import annotations

import json
from typing import Sequence

from .analyzer import FileReport

SEV_ICON = {"error": "X", "warning": "!", "info": "i"}


def _bar(score: int) -> str:
    filled = max(0, min(10, round(score / 10)))
    return "#" * filled + "." * (10 - filled)


def render_table(reports: Sequence[FileReport]) -> str:
    lines: list[str] = []
    lines.append("context-lint report")
    lines.append("=" * 68)
    for r in reports:
        lines.append(f"\n{r.path}")
        lines.append(
            f"  {r.lines} lines | {r.chars} chars | ~{r.tokens} tokens | "
            f"{r.rules} rules | score {r.score}/100 [{_bar(r.score)}]"
        )
        if not r.findings:
            lines.append("  OK - no issues found")
            continue
        for f in r.findings:
            icon = SEV_ICON.get(f.severity, "?")
            lines.append(f"  [{icon}] L{f.line} {f.kind}: {f.message}")
    total_err = sum(r.count("error") for r in reports)
    total_warn = sum(r.count("warning") for r in reports)
    lines.append("")
    lines.append("-" * 68)
    lines.append(f"TOTAL: {len(reports)} file(s), {total_err} error, {total_warn} warning")
    return "\n".join(lines)


def render_json(reports: Sequence[FileReport]) -> str:
    payload = {
        "tool": "context-lint",
        "summary": {
            "files": len(reports),
            "errors": sum(r.count("error") for r in reports),
            "warnings": sum(r.count("warning") for r in reports),
        },
        "files": [r.as_dict() for r in reports],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def render_md(reports: Sequence[FileReport]) -> str:
    out: list[str] = ["# context-lint report", ""]
    out.append("| File | Lines | Tokens | Rules | Score | Errors | Warnings |")
    out.append("|------|-------|--------|-------|-------|--------|----------|")
    for r in reports:
        out.append(
            f"| {r.path} | {r.lines} | ~{r.tokens} | {r.rules} | {r.score} | "
            f"{r.count('error')} | {r.count('warning')} |"
        )
    out.append("")
    for r in reports:
        out.append(f"## {r.path}")
        out.append("")
        if not r.findings:
            out.append("No issues found.")
        else:
            out.append("| Line | Severity | Kind | Message |")
            out.append("|------|----------|------|---------|")
            for f in r.findings:
                msg = f.message.replace("|", "\\|")
                out.append(f"| {f.line} | {f.severity} | {f.kind} | {msg} |")
        out.append("")
    return "\n".join(out)


def render(reports: Sequence[FileReport], fmt: str) -> str:
    return {
        "table": render_table,
        "json": render_json,
        "md": render_md,
    }[fmt](reports)
