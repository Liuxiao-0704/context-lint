"""Core analysis engine for context-lint.

No third-party dependencies. Token estimation is heuristic and documented
in README; it is meant for relative comparison, not billing.
"""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

# Files that commonly carry instructions to coding agents.
INSTRUCTION_NAMES = {
    "claude.md", "agents.md", "skill.md", "readme.md",
    ".cursorrules", "copilot-instructions.md", "gemini.md",
    "instructions.md", "system.md", "prompt.md",
}

# Heuristic token weights (documented in README).
CJK_RE = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")
WORD_RE = re.compile(r"[A-Za-z]+(?:['-][A-Za-z]+)*")
NUM_RE = re.compile(r"\d+(?:[.,]\d+)*")

# Imperative / directive markers by language.
AFFIRMATIVE = re.compile(
    r"\b(always|must|do|use|ensure|never forget|keep|include|require|should)\b",
    re.I,
)
NEGATIVE = re.compile(
    r"\b(never|don't|do not|must not|mustn't|avoid|forbid|prohibit|ban|no )\b",
    re.I,
)
CJK_AFFIRMATIVE = re.compile(r"(必须|一定要|总是|始终|务必|应当|需要)")
CJK_NEGATIVE = re.compile(r"(禁止|不要|不可|不得|切勿|绝不能|千万别)")

# Weak / hedging language that weakens an instruction.
WEAK_WORDS = re.compile(
    r"\b(try to|maybe|might|perhaps|consider|somewhat|possibly|generally|"
    r"usually|ideally|preferably|if possible|when possible|feel free)\b",
    re.I,
)
CJK_WEAK = re.compile(r"(尽量|可能|也许|或许|考虑|一般|通常|最好|建议|可以斟酌)")

# Leftover template placeholders. Generic <...> is intentionally excluded:
# docs legitimately use angle brackets for variable names and examples.
PLACEHOLDER = re.compile(
    r"(?<![\w])(TODO|FIXME|TBD|PLACEHOLDER)(?![\w])"
    r"|\{\{[^}]{0,60}\}\}"
    r"|【\s*(待填|待补|TODO|占位)\s*】"
    r"|<(?:your[_-]|insert[_-]|replace[_-]|enter[_-])[a-z_-]*>"
    r"|<\s*(?:your[ _-]*)?(?:name|path|file|filename|value|here|placeholder|xxx|arg|param|variable|input)\s*>",
    re.I,
)

# List item / rule line detection.
LIST_ITEM = re.compile(r"^\s*(?:[-*+]\s+|\d+[.)]\s+|•\s+)")


@dataclass
class Finding:
    kind: str
    severity: str          # error | warning | info
    line: int
    template: str          # i18n message key
    params: dict = field(default_factory=dict)
    snippet: str = ""
    message: str = ""      # resolved zh message (set by factory)

    def as_dict(self) -> dict:
        return {
            "kind": self.kind,
            "severity": self.severity,
            "line": self.line,
            "message": self.message,
            "snippet": self.snippet.strip()[:160],
        }


def _finding(kind: str, severity: str, lineno: int, snippet: str,
             lang: str = "zh", **params) -> Finding:
    """Build a Finding with both a stable template key and a resolved zh message."""
    from .i18n import t
    return Finding(
        kind=kind,
        severity=severity,
        line=lineno,
        template=kind,
        params=params,
        snippet=snippet,
        message=t(kind, "zh", **params),
    )


@dataclass
class FileReport:
    path: str
    lines: int = 0
    chars: int = 0
    tokens: int = 0
    rules: int = 0
    findings: list[Finding] = field(default_factory=list)

    def count(self, severity: str) -> int:
        return sum(1 for f in self.findings if f.severity == severity)

    @property
    def score(self) -> int:
        """Deduction score; 100 is clean. Lower is worse."""
        penalty = sum(
            {"error": 15, "warning": 6, "info": 1}[f.severity]
            for f in self.findings
        )
        return max(0, 100 - penalty)

    def as_dict(self) -> dict:
        return {
            "path": self.path,
            "metrics": {
                "lines": self.lines,
                "chars": self.chars,
                "est_tokens": self.tokens,
                "rules": self.rules,
                "score": self.score,
            },
            "findings": [f.as_dict() for f in self.findings],
        }


def estimate_tokens(text: str) -> int:
    """Heuristic token estimate.

    CJK char ~= 1 token, ASCII word ~= 1.3 tokens, number ~= 0.7 token,
    whitespace/punctuation ~= 0.3 token. Approximate; use for comparison.
    """
    cjk = len(CJK_RE.findall(text))
    words = len(WORD_RE.findall(text))
    nums = len(NUM_RE.findall(text))
    other = len(text) - sum(len(m) for m in CJK_RE.findall(text)) \
        - sum(len(m) for m in WORD_RE.findall(text)) \
        - sum(len(m) for m in NUM_RE.findall(text))
    return max(0, int(round(cjk * 1.0 + words * 1.3 + nums * 0.7 + other * 0.3)))


def _norm(text: str) -> str:
    """Normalize a rule for duplicate comparison."""
    t = text.lower()
    t = re.sub(r"[\s`*_>#\-]+", " ", t)
    t = re.sub(r"[^\w\u4e00-\u9fff ]", "", t)
    return t.strip()


def _similar(a: str, b: str) -> float:
    """Character-level similarity. Works for CJK (no spaces) and English."""
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def is_instruction_file(path: Path) -> bool:
    return path.name.lower() in INSTRUCTION_NAMES


def collect_files(paths: Iterable[str], recursive: bool = False,
                  only_instructions: bool = False) -> list[Path]:
    """Resolve input paths into a list of files to analyze."""
    out: list[Path] = []
    for raw in paths:
        p = Path(raw)
        if p.is_file():
            out.append(p)
        elif p.is_dir():
            it = p.rglob("*") if recursive else p.glob("*")
            for child in it:
                if child.is_file() and (not only_instructions or is_instruction_file(child)):
                    out.append(child)
    # stable de-dup preserving order
    seen: set[str] = set()
    uniq: list[Path] = []
    for p in out:
        key = str(p.resolve()).lower()
        if key not in seen:
            seen.add(key)
            uniq.append(p)
    return uniq


def analyze_file(path: Path, budget: int | None = None,
                 config: dict | None = None) -> FileReport:
    """Analyze a single file and return a structured report."""
    config = config or {}
    ignore = set(config.get("ignore", []) or [])
    long_line_max = config.get("long_line", 240)
    similarity = config.get("similarity", 0.72)
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    rep = FileReport(path=str(path), lines=len(lines), chars=len(text),
                     tokens=estimate_tokens(text))

    rules: list[tuple[int, str]] = []       # (line_no, normalized)
    raw_rules: list[tuple[int, str]] = []   # (line_no, original)
    seen_weak: set[int] = set()

    for i, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped:
            continue
        is_rule = bool(LIST_ITEM.match(line)) or bool(
            AFFIRMATIVE.search(stripped) or NEGATIVE.search(stripped)
            or CJK_AFFIRMATIVE.search(stripped) or CJK_NEGATIVE.search(stripped)
        )
        if is_rule:
            norm = _norm(stripped)
            if len(norm) >= 4:
                rules.append((i, norm))
                raw_rules.append((i, stripped))

        # Weak language
        if WEAK_WORDS.search(stripped) or CJK_WEAK.search(stripped):
            if i not in seen_weak:
                m = WEAK_WORDS.search(stripped) or CJK_WEAK.search(stripped)
                rep.findings.append(_finding(
                    "weak_language", "warning", i, stripped, word=m.group(0),
                ))
                seen_weak.add(i)

        # Placeholders
        for m in PLACEHOLDER.finditer(stripped):
            if m.group(0).lower() in ("<p>", "<br>"):
                continue
            rep.findings.append(_finding(
                "placeholder", "error", i, stripped, word=m.group(0),
            ))

        # Overlong single line
        if len(stripped) > long_line_max:
            rep.findings.append(_finding(
                "long_line", "warning", i, stripped[:120], chars=len(stripped),
            ))

    rep.rules = len(rules)

    # Polarity per rule. Negation wins ("Never use X" is negative even though
    # "use" is an affirmative verb). Used to route opposites to contradiction.
    def polarity(text: str) -> int:
        neg = bool(NEGATIVE.search(text) or CJK_NEGATIVE.search(text))
        if neg:
            return -1
        aff = bool(AFFIRMATIVE.search(text) or CJK_AFFIRMATIVE.search(text))
        return 1 if aff else 0

    pol = [polarity(t) for _, t in raw_rules]

    # Duplicate rules (pairwise). Opposite-polarity pairs are handled below.
    reported: set[tuple[int, int]] = set()
    for a in range(len(rules)):
        for b in range(a + 1, len(rules)):
            la, na = rules[a]
            lb, nb = rules[b]
            if pol[a] * pol[b] == -1:  # one affirmative, one negative
                continue
            if na == nb or _similar(na, nb) >= similarity:
                if (la, lb) in reported:
                    continue
                reported.add((la, lb))
                rep.findings.append(_finding(
                    "duplicate_rule", "warning", lb,
                    raw_rules[b][1] if b < len(raw_rules) else nb, line=la,
                ))

    # Contradictory directives: same subject, one affirmative one negative.
    for a in range(len(raw_rules)):
        la, ta = raw_rules[a]
        if pol[a] == 0:
            continue
        for b in range(a + 1, len(raw_rules)):
            lb, tb = raw_rules[b]
            if pol[b] == 0 or pol[a] * pol[b] != -1:
                continue
            if _similar(_norm(ta), _norm(tb)) >= 0.45:
                rep.findings.append(_finding(
                    "contradiction", "error", lb, tb, line=la,
                ))

    # Budget check
    if budget is not None and rep.tokens > budget:
        rep.findings.append(_finding(
            "over_budget", "error", 1, "",
            tokens=rep.tokens, budget=budget, over=rep.tokens - budget,
        ))

    # Drop ignored kinds
    if ignore:
        rep.findings = [f for f in rep.findings if f.kind not in ignore]

    rep.findings.sort(key=lambda f: (f.line, f.severity))
    return rep


def analyze(paths: Iterable[str], recursive: bool = False,
            only_instructions: bool = False,
            budget: int | None = None,
            config: dict | None = None) -> list[FileReport]:
    files = collect_files(paths, recursive=recursive,
                          only_instructions=only_instructions)
    return [analyze_file(f, budget=budget, config=config) for f in files]
