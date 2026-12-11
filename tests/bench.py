"""Benchmark DupeScope on any folder and print a shareable table.

    python tests/bench.py D:\\Photos
    python tests/bench.py C:\\Windows\\System32 --min-size 1MB --repeat 3 --json bench.json
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from dupescope.scanner import Options, human, scan  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--min-size", default="4096")
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--json", default=None)
    a = ap.parse_args()

    def parse_size(t: str) -> int:
        t = t.lower()
        for suf, m in (("gb", 1024 ** 3), ("mb", 1024 ** 2), ("kb", 1024), ("b", 1)):
            if t.endswith(suf):
                return int(float(t[: -len(suf)]) * m)
        return int(t)

    min_size = parse_size(a.min_size)
    print(f"# DupeScope benchmark - {platform.platform()}, Python {platform.python_version()}")
    print(f"# min_size={human(min_size)}, repeat={a.repeat}")
    print()
    print("| Target | Files | Size | Time (best) | Rate | Sets | Reclaimable |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    results = []
    for target in a.paths:
        best = None
        runs = []
        for _ in range(a.repeat):
            t0 = time.perf_counter()
            res = scan(Options(root=target, min_size=min_size))
            dt = time.perf_counter() - t0
            runs.append(dt)
            if best is None or dt < best[0]:
                best = (dt, res)
        dt, res = best
        rate = res.files_seen / dt if dt else 0
        print(f"| `{target}` | {res.files_seen:,} | {human(res.bytes_seen)} | {dt:.2f} s | "
              f"{rate:,.0f} files/s | {len(res.groups):,} | {human(res.wasted)} |")
        results.append({
            "target": target, "files": res.files_seen, "bytes": res.bytes_seen,
            "seconds_best": round(dt, 3), "seconds_all": [round(r, 3) for r in runs],
            "median": round(statistics.median(runs), 3),
            "files_per_second": round(rate, 1),
            "groups": len(res.groups), "wasted_bytes": res.wasted,
            "errors": len(res.errors),
        })
    if a.json:
        Path(a.json).write_text(json.dumps({
            "machine": platform.platform(), "python": platform.python_version(),
            "cpu_count": os.cpu_count(), "min_size": min_size, "results": results,
        }, indent=2), encoding="utf-8")
        print(f"\njson -> {a.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
