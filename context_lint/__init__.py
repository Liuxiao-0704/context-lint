"""context-lint: lint AI agent instruction files.

Scans CLAUDE.md, AGENTS.md, SKILL.md, .cursorrules and friends for bloated
token budgets, duplicate rules, contradictory directives, weak language and
leftover placeholders. Standard library only.
"""

__version__ = "0.1.0"
__all__ = ["analyzer", "report", "cli"]
