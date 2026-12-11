"""Headless interface - this is what people script against.

    dupescope --cli scan D:\\Photos --json report.json
    dupescope --cli scan D:\\Photos --keep keep-newest --apply
    dupescope --cli scan D:\\ --min-size 1MB --csv dups.csv --quiet
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time

from . import __version__
from .recycle import permanent, recycle
from .rules import STRATEGIES, plan
from .scanner import Options, fmt_speed, human, scan


def parse_size(text: str) -> int:
    t = str(text).strip().lower().replace("_", "")
    mult = 1
    for suffix, m in (("tb", 1024 ** 4), ("gb", 1024 ** 3), ("mb", 1024 ** 2),
                      ("kb", 1024), ("b", 1)):
        if t.endswith(suffix):
            t = t[: -len(suffix)]
            mult = m
            break
    try:
        return int(float(t) * mult)
    except ValueError:
        raise argparse.ArgumentTypeError(f"bad size: {text}")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="dupescope --cli",
        description="Find (and optionally remove) duplicate files. Byte-exact, offline.",
        epilog="Strategies: " + ", ".join(STRATEGIES),
    )
    p.add_argument("--version", action="version", version=f"DupeScope {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("scan", help="scan a folder for duplicates")
    s.add_argument("path")
    s.add_argument("--min-size", type=parse_size, default=4096, help="ignore files smaller than this (default 4KB)")
    s.add_argument("--hidden", action="store_true", help="include hidden/system files")
    s.add_argument("--follow", action="store_true", help="follow junctions and symlinks")
    s.add_argument("--ext", default="", help="comma list, e.g. .jpg,.png,.mp4")
    s.add_argument("--threads", type=int, default=0)
    s.add_argument("--json", metavar="FILE", help="write a full JSON report")
    s.add_argument("--csv", metavar="FILE", help="write one row per duplicate path")
    s.add_argument("--keep", choices=list(STRATEGIES), default="keep-shortest")
    s.add_argument("--apply", action="store_true", help="actually delete the planned losers")
    s.add_argument("--permanent", action="store_true", help="skip the Recycle Bin (irreversible)")
    s.add_argument("--yes", action="store_true", help="no prompt (for scripts)")
    s.add_argument("--quiet", action="store_true")
    s.add_argument("--top", type=int, default=10, help="rows to print (default 10)")
    return p


def _confirm(msg: str) -> bool:
    try:
        return input(msg + " [y/N] ").strip().lower() in ("y", "yes")
    except EOFError:
        return False


def cmd_scan(a) -> int:
    exts = tuple(e.strip().lower() if e.strip().startswith(".") else "." + e.strip().lower()
                 for e in a.ext.split(",") if e.strip())
    opts = Options(root=a.path, min_size=a.min_size, include_hidden=a.hidden,
                   follow_symlinks=a.follow, extensions=exts, threads=a.threads)
    last = [0.0]

    def progress(stage, done, total, path):
        if a.quiet or stage == "done":
            return
        now = time.time()
        if now - last[0] < 0.25:
            return
        last[0] = now
        tail = f"{done:,}" + (f"/{total:,}" if total else "")
        sys.stderr.write(f"\r  {stage:<6} {tail} files  {path[:70]:<70}")
        sys.stderr.flush()

    if not a.quiet:
        print(f"DupeScope {__version__} - scanning {opts.root}")
    res = scan(opts, progress=progress)
    if not a.quiet:
        sys.stderr.write("\r" + " " * 100 + "\r")

    print()
    print(f"  files scanned : {res.files_seen:,} ({human(res.bytes_seen)})")
    print(f"  hashed        : {res.hashed:,} candidate groups, {res.candidates:,} files")
    print(f"  duplicates    : {res.dupes:,} files in {len(res.groups):,} groups")
    print(f"  reclaimable   : {human(res.wasted)}")
    print(f"  elapsed       : {res.seconds:.2f}s  ({fmt_speed(res)})")
    if res.errors:
        print(f"  unreadable    : {len(res.errors)} (first: {res.errors[0][1][:80]})")

    for i, g in enumerate(res.groups[: a.top], 1):
        keep_i = 0
        losers = plan(g.paths, a.keep)
        print(f"\n  [{i}] {human(g.size)} x {g.count} = {human(g.wasted)} wasted")
        for p in g.paths:
            mark = "-" if p in losers else "+"
            print(f"      {mark} {p}")

    if a.json:
        from .rules import keep_index
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump({
                "version": __version__, "root": opts.root, "keep": a.keep,
                "files_seen": res.files_seen, "bytes_seen": res.bytes_seen,
                "dupes": res.dupes, "wasted_bytes": res.wasted,
                "seconds": round(res.seconds, 3),
                "groups": [{
                    "size": g.size,
                    "digest": g.digest,
                    "keep": g.paths[keep_index(g.paths, a.keep)],
                    "paths": g.paths,
                    "wasted_bytes": g.wasted,
                } for g in res.groups],
                "errors": [{"path": p, "error": e} for p, e in res.errors],
            }, fh, indent=2, ensure_ascii=False)
        print(f"\n  json -> {a.json}")

    if a.csv:
        with open(a.csv, "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["set", "size_bytes", "blake2b", "action", "path"])
            for i, g in enumerate(res.groups):
                losers = set(plan(g.paths, a.keep))
                for p in g.paths:
                    w.writerow([i, g.size, g.digest, "delete" if p in losers else "keep", p])
        print(f"  csv  -> {a.csv}")

    if not a.apply or not res.groups:
        return 0

    targets = [p for g in res.groups for p in plan(g.paths, a.keep)]
    print(f"\n  plan: delete {len(targets):,} files, reclaim ~{human(res.wasted)}"
          f" (strategy: {a.keep}, {'permanent' if a.permanent else 'recycle bin'})")
    if not a.yes and not _confirm("  Proceed?"):
        print("  cancelled - nothing was deleted")
        return 0
    deleter = permanent if a.permanent else recycle
    t0 = time.time()
    deleted, errors = deleter(targets)
    print(f"  deleted {len(deleted):,} files in {time.time() - t0:.1f}s"
          + (f", {len(errors)} skipped" if errors else ""))
    for p, e in errors[:5]:
        print(f"    ! {p}: {e}")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.cmd == "scan":
        return cmd_scan(args)
    return 2


if __name__ == "__main__":
    sys.exit(main())
