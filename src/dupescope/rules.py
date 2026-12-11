"""Which copy survives? Pure functions so the GUI/CLI/tests agree."""
from __future__ import annotations

import os

STRATEGIES = {
    "keep-oldest": "Oldest copy (first in, safest for photo libraries)",
    "keep-newest": "Newest copy (last edited wins)",
    "keep-shortest": "Shortest path (usually the 'real' copy, not a backup)",
    "keep-longest": "Longest path (usually the archived copy)",
    "keep-first": "Alphabetical (first path wins, fully deterministic)",
}


def _mtime(p: str) -> float:
    try:
        return os.stat(p).st_mtime
    except OSError:
        return 0.0


def keep_index(paths: list[str], strategy: str = "keep-shortest") -> int:
    if not paths:
        return -1
    if strategy == "keep-oldest":
        return min(range(len(paths)), key=lambda i: (_mtime(paths[i]), paths[i]))
    if strategy == "keep-newest":
        return max(range(len(paths)), key=lambda i: (_mtime(paths[i]), paths[i]))
    if strategy == "keep-longest":
        return max(range(len(paths)), key=lambda i: (len(paths[i]), paths[i]))
    if strategy == "keep-first":
        return min(range(len(paths)), key=lambda i: paths[i].lower())
    return min(range(len(paths)), key=lambda i: (len(paths[i]), paths[i].lower()))


def plan(paths: list[str], strategy: str = "keep-shortest") -> list[str]:
    """Return the paths that should be deleted (everything but the keeper)."""
    k = keep_index(paths, strategy)
    return [p for i, p in enumerate(paths) if i != k]


def apply_to_groups(groups, strategy: str = "keep-shortest") -> dict[int, list[str]]:
    """Map group index -> deletion list."""
    return {i: plan(g.paths, strategy) for i, g in enumerate(groups)}
