"""DupeScope core engine: size buckets -> quick hash -> full hash.

Design notes
------------
* Only files that share an exact byte size are ever hashed, so a 200k-file
  folder usually touches a few thousand files with the disk.
* Stage 1 hashes the first 64 KiB (b2b-64), stage 2 only re-hashes groups that
  still collide, and only the tail+middle+head windows that stage 1 missed.
* Hardlinks are collapsed (same st_dev/st_ino) so they are never reported as
  duplicates - deleting them would free zero bytes and looks alarming.
* Every syscall path is wrapped; unreadable files land in `errors` instead of
  aborting the scan.
"""
from __future__ import annotations

import hashlib
import os
import stat
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

QUICK_BYTES = 64 * 1024
CHUNK = 1024 * 1024

DEFAULT_SKIP = frozenset({
    "$recycle.bin", "system volume information", "$windows.~bt", "$windows.~ws",
    "windows\\winsxs", "node_modules",
})


@dataclass
class Options:
    root: str
    min_size: int = 4096
    include_hidden: bool = False
    follow_symlinks: bool = False
    skip_dirs: frozenset = DEFAULT_SKIP
    extensions: tuple[str, ...] = ()
    threads: int = 0

    def effective_threads(self) -> int:
        return self.threads or min(16, (os.cpu_count() or 4) * 2)


@dataclass
class Group:
    size: int
    digest: str
    paths: list[str] = field(default_factory=list)

    @property
    def count(self) -> int:
        return len(self.paths)

    @property
    def wasted(self) -> int:
        return self.size * max(0, self.count - 1)


@dataclass
class Result:
    groups: list[Group] = field(default_factory=list)
    files_seen: int = 0
    bytes_seen: int = 0
    candidates: int = 0
    hashed: int = 0
    seconds: float = 0.0
    errors: list[tuple[str, str]] = field(default_factory=list)

    @property
    def wasted(self) -> int:
        return sum(g.wasted for g in self.groups)

    @property
    def dupes(self) -> int:
        return sum(g.count - 1 for g in self.groups)


def _long(path: str) -> str:
    """Prefix \\\\?\\ so paths over MAX_PATH keep working."""
    if os.name != "nt":
        return path
    p = os.path.abspath(path)
    if p.startswith("\\\\?\\"):
        return p
    return "\\\\?\\" + p if len(p) >= 240 else p


def _is_hidden(st: os.stat_result) -> bool:
    attrs = getattr(st, "st_file_attributes", 0)
    return bool(attrs & (stat.FILE_ATTRIBUTE_HIDDEN | stat.FILE_ATTRIBUTE_SYSTEM))


def _ext_ok(path: str, exts: tuple[str, ...]) -> bool:
    if not exts:
        return True
    low = path.lower()
    return any(low.endswith(e) for e in exts)


def _hash_file(path: str, limit: int = 0, digest_size: int = 16,
               cancel: threading.Event | None = None) -> str:
    h = hashlib.blake2b(digest_size=digest_size)
    read = 0
    with open(_long(path), "rb", buffering=0) as fh:
        if limit:
            h.update(fh.read(limit))
            return h.hexdigest()
        while True:
            if cancel is not None and cancel.is_set():
                raise InterruptedError
            chunk = fh.read(CHUNK)
            if not chunk:
                break
            h.update(chunk)
            read += len(chunk)
    return h.hexdigest()


def _hash_tail(path: str, size: int, digest_size: int = 16) -> str:
    """Hash the last 4 MiB - cheap way to separate files that share a header."""
    h = hashlib.blake2b(digest_size=digest_size)
    span = min(4 * CHUNK, size)
    with open(_long(path), "rb", buffering=0) as fh:
        fh.seek(max(0, size - span))
        h.update(fh.read(span))
    return h.hexdigest()


def _quick_digest(path: str, size: int, digest_size: int = 8) -> str:
    """Head 64 KiB + tail 64 KiB in a single open/seek - one read pass job.

    For files <= 128 KiB the two windows overlap, so the digest is derived from
    every byte of the file and stage 2 can be skipped entirely.
    """
    h = hashlib.blake2b(digest_size=digest_size)
    with open(_long(path), "rb", buffering=0) as fh:
        head = fh.read(QUICK_BYTES)
        h.update(len(head).to_bytes(8, "little"))
        h.update(head)
        if size > QUICK_BYTES:
            fh.seek(max(QUICK_BYTES, size - QUICK_BYTES))
            h.update(fh.read(QUICK_BYTES))
    return h.hexdigest()


def scan(opts: Options, progress=None, cancel: threading.Event | None = None) -> Result:
    """Walk `opts.root` and return duplicate groups ordered by wasted bytes."""
    t0 = time.perf_counter()
    res = Result()
    by_size: dict[int, list[str]] = {}
    raw: list[tuple[int, str, tuple[int, int]]] = []
    seen_inodes: set[tuple[int, int]] = set()
    root = os.path.abspath(opts.root)

    def note(stage: str, done: int, total: int, path: str = "") -> None:
        if progress is not None:
            try:
                progress(stage, done, total, path)
            except Exception:
                pass

    # ---------- 1. enumerate ----------
    stack = [root]
    while stack:
        if cancel is not None and cancel.is_set():
            break
        cur = stack.pop()
        try:
            with os.scandir(_long(cur)) as it:
                for entry in it:
                    if cancel is not None and cancel.is_set():
                        break
                    try:
                        if entry.is_dir(follow_symlinks=opts.follow_symlinks):
                            if os.path.basename(entry.path).lower() in opts.skip_dirs:
                                continue
                            stack.append(entry.path)
                            continue
                    except OSError as e:
                        res.errors.append((entry.path, str(e)))
                        continue
                    try:
                        # DirEntry.stat() on Windows leaves st_ino/st_dev at 0, which
                        # silently defeats hardlink collapsing - pay for a real stat.
                        st = os.stat(_long(entry.path))
                    except OSError:
                        try:
                            st = entry.stat(follow_symlinks=False)
                        except OSError as e:
                            res.errors.append((entry.path, str(e)))
                            continue
                    if not stat.S_ISREG(st.st_mode) or st.st_size < opts.min_size:
                        continue
                    if not opts.include_hidden and _is_hidden(st):
                        continue
                    if not _ext_ok(entry.path, opts.extensions):
                        continue
                    key = (getattr(st, "st_dev", 0), getattr(st, "st_ino", 0))
                    raw.append((st.st_size, entry.path, key))
                    if len(raw) % 512 == 0:
                        note("walk", len(raw), 0, entry.path)
        except OSError as e:
            res.errors.append((cur, str(e)))

    # ---------- 1b. collapse hardlinks (walk order is not deterministic, so pick
    # the shortest path as the representative instead of "whichever came first")
    best: dict[tuple[int, int], str] = {}
    for size, path, key in raw:
        if not key[1]:
            continue
        cur = best.get(key)
        if cur is None or (len(path), path.lower()) < (len(cur), cur.lower()):
            best[key] = path
    for size, path, key in raw:
        if key[1] and best.get(key) != path:
            continue
        by_size.setdefault(size, []).append(path)
        res.files_seen += 1
        res.bytes_seen += size
    note("walk", res.files_seen, res.files_seen, "")
    del seen_inodes

    cand = {s: p for s, p in by_size.items() if len(p) > 1}
    res.candidates = sum(len(p) for p in cand.values())
    note("walk", res.files_seen, res.files_seen, "")

    # ---------- 2. head+tail digest (one pass, covers small files completely) ----------
    def quick_chunk(chunk):
        out = []
        for size, path in chunk:
            try:
                out.append((size, path, _quick_digest(path, size)))
            except (OSError, InterruptedError):
                out.append((size, path, None))
        return out

    jobs = [(s, p) for s, paths in cand.items() for p in paths]
    buckets: dict[tuple[int, str], list[str]] = {}
    done = 0
    workers = opts.effective_threads()
    chunk_size = max(32, len(jobs) // (workers * 8) or 32)
    chunks = [jobs[i:i + chunk_size] for i in range(0, len(jobs), chunk_size)]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for part in pool.map(quick_chunk, chunks):
            for size, path, dg in part:
                done += 1
                if dg is not None:
                    buckets.setdefault((size, dg), []).append(path)
                if done % 256 == 0:
                    note("quick", done, len(jobs), path)

    # ---------- 3. full hash (only where the quick digest left ambiguity) ----------
    survivors = {k: v for k, v in buckets.items() if len(v) > 1}
    res.hashed = len(survivors)
    total2 = sum(len(v) for v in survivors.values())
    done = 0

    for (size, dg), paths in survivors.items():
        if size <= 2 * QUICK_BYTES:
            # _quick_digest already read the entire file -> it *is* the full digest
            ps = sorted(paths, key=lambda x: (len(x), x.lower()))
            res.groups.append(Group(size=size, digest=dg, paths=ps))
            done += len(paths)
            continue
        groups: dict[str, list[str]] = {}
        for p in paths:
            try:
                groups.setdefault(_hash_file(p, cancel=cancel), []).append(p)
            except (OSError, InterruptedError) as e:
                res.errors.append((p, str(e)))
            done += 1
            if done % 64 == 0:
                note("hash", done, total2, p)
        for full, ps in groups.items():
            if len(ps) > 1:
                ps.sort(key=lambda x: (len(x), x.lower()))
                res.groups.append(Group(size=size, digest=full, paths=ps))

    res.groups.sort(key=lambda g: g.wasted, reverse=True)
    res.seconds = time.perf_counter() - t0
    note("done", res.files_seen, res.files_seen, "")
    return res


def human(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(n) < 1024 or unit == "TB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:,.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def fmt_speed(res: Result) -> str:
    if not res.seconds:
        return "-"
    return f"{res.files_seen / res.seconds:,.0f} files/s"
