"""Config file loading. Looks for .contextlintrc (JSON) up the directory tree.

Example .contextlintrc:
{
  "budget": 2000,
  "ignore": ["weak_language"],
  "long_line": 200,
  "similarity": 0.8
}
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

CONFIG_NAME = ".contextlintrc"

DEFAULTS: dict[str, Any] = {
    "budget": None,
    "ignore": [],
    "long_line": 240,
    "similarity": 0.72,
}


def find_config(start: Path) -> Path | None:
    """Walk up from start looking for a config file."""
    cur = start.resolve()
    if cur.is_file():
        cur = cur.parent
    for d in [cur, *cur.parents]:
        candidate = d / CONFIG_NAME
        if candidate.is_file():
            return candidate
    return None


def load_config(start: Path | None = None) -> dict[str, Any]:
    """Load config with defaults merged in. Invalid JSON is ignored."""
    cfg = dict(DEFAULTS)
    if start is None:
        start = Path.cwd()
    path = find_config(Path(start))
    if path:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                cfg.update(data)
        except (json.JSONDecodeError, OSError):
            pass
    return cfg
