"""Output formatters: table (terminal), json, markdown. Bilingual via i18n."""

from __future__ import annotations

import json
from typing import Sequence

from .analyzer import FileReport
from .i18n import t

SEV_ICON = {"error": "X", "warning": "!", "info": "i"}


def _bar(score: int) -> str:
    filled = max(0, min(10, round(score / 10)))
    return "#" * filled + "." * (10 - filled)


def _msg(f, lang: str) -> str:
    """Resolve a finding message in the requested language."""
    return t(f.template, lang, **f.params) if f.params else t(f.template, lang)


def render_table(reports: Sequence[FileReport], lang: str = "zh") -> str:
    lines: list[str] = []
    lines.append(t("report_title", lang))
    lines.append("=" * 68)
    for r in reports:
        lines.append(f"\n{r.path}")
        m = t("metrics", lang, lines=r.lines, chars=r.chars,
              tokens=r.tokens, rules=r.rules, score=r.score)
        lines.append(f"  {m} [{_bar(r.score)}]")
        if not r.findings:
            lines.append(f"  {t('no_issues', lang)}")
            continue
        for f in r.findings:
            icon = SEV_ICON.get(f.severity, "?")
            kind = t(f"kind_{f.kind}", lang)
            lines.append(f"  [{icon}] L{f.line} {kind}: {_msg(f, lang)}")
    total_err = sum(r.count("error") for r in reports)
    total_warn = sum(r.count("warning") for r in reports)
    lines.append("")
    lines.append("-" * 68)
    lines.append(t("total", lang, files=len(reports),
                   errors=total_err, warnings=total_warn))
    return "\n".join(lines)


def render_json(reports: Sequence[FileReport], lang: str = "zh") -> str:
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


def render_md(reports: Sequence[FileReport], lang: str = "zh") -> str:
    out: list[str] = [f"# {t('report_title', lang)}", ""]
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
            out.append(t("no_issues", lang))
        else:
            out.append("| Line | Severity | Kind | Message |")
            out.append("|------|----------|------|---------|")
            for f in r.findings:
                msg = _msg(f, lang).replace("|", "\\|")
                out.append(f"| {f.line} | {f.severity} | {f.kind} | {msg} |")
        out.append("")
    return "\n".join(out)


def render(reports: Sequence[FileReport], fmt: str, lang: str = "zh") -> str:
    fn = {"table": render_table, "json": render_json, "md": render_md}[fmt]
    return fn(reports, lang)
