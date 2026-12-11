"""Engine + CLI tests. Run: python tests/test_scanner.py  (any cwd)"""
from __future__ import annotations

import json
import os
import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from dupescope.rules import keep_index, plan            # noqa: E402
from dupescope.scanner import Options, human, scan      # noqa: E402

ok = fail = 0


def check(name, fn):
    global ok, fail
    try:
        fn()
        ok += 1
        print(f"[ok]   {name}")
    except Exception as e:  # noqa: BLE001
        fail += 1
        print(f"[FAIL] {name}: {e!r}")


def make_corpus() -> Path:
    tmp = Path(tempfile.mkdtemp())
    rnd = random.Random(1234)

    def blob(n):
        return bytes(rnd.getrandbits(8) for _ in range(n))

    a = tmp / "a"; a.mkdir()
    b = tmp / "b"; b.mkdir()
    c = tmp / "deep" / "c"; c.mkdir(parents=True)

    big = blob(200_000)
    (a / "photo.jpg").write_bytes(big)
    (b / "photo copy.jpg").write_bytes(big)
    (c / "photo backup.jpg").write_bytes(big)

    mid = blob(9_000)
    (a / "doc.pdf").write_bytes(mid)
    (b / "doc (1).pdf").write_bytes(mid)

    # same size, different content -> must NOT be grouped
    (a / "same-size-1.bin").write_bytes(b"\x11" * 12_345)
    (a / "same-size-2.bin").write_bytes(b"\x22" * 12_345)

    # below default min size -> ignored
    (a / "tiny.txt").write_bytes(b"hello")
    (b / "tiny.txt").write_bytes(b"hello")

    # unique file
    (a / "unique.txt").write_bytes(blob(7_777))

    # hardlink pair: same bytes, same inode -> one entry only
    try:
        os.link(a / "photo.jpg", c / "hardlink.jpg")
    except OSError:
        pass
    return tmp


def test_groups():
    tmp = make_corpus()
    res = scan(Options(root=str(tmp), min_size=4096))
    sizes = sorted(g.size for g in res.groups)
    assert sizes == [9_000, 200_000], f"unexpected groups {sizes}"
    assert res.dupes == 3, res.dupes          # 2 extra photos + 1 extra doc
    assert res.wasted == 400_000 + 9_000, res.wasted
    assert res.files_seen == 8, res.files_seen  # 9 candidates minus the collapsed hardlink
    assert res.groups[0].size == 200_000, "sorted by wasted desc"
    assert len(res.groups[0].paths) == 3, "hardlink collapsed"
    print(f"       {res.files_seen} files, {res.seconds*1000:.0f} ms, "
          f"wasted={human(res.wasted)}")


def test_rules():
    p = [r"C:\x\a.jpg", r"C:\x\longer-path\b.jpg"]
    assert plan(p, "keep-shortest") == [p[1]]
    assert plan(p, "keep-longest") == [p[0]]
    assert keep_index(p, "keep-first") == 0
    assert len(plan(p, "keep-newest")) == 1


def test_min_size_filter():
    tmp = make_corpus()
    res = scan(Options(root=str(tmp), min_size=1))
    assert any(g.size == 5 for g in res.groups), "tiny.txt pair should appear at min_size=1"


def test_extension_filter():
    tmp = make_corpus()
    res = scan(Options(root=str(tmp), min_size=1, extensions=(".jpg",)))
    assert all(p.endswith(".jpg") for g in res.groups for p in g.paths)
    assert not any(g.size == 9_000 for g in res.groups)


def test_human():
    assert human(999) == "999 B"
    assert human(1024) == "1.0 KB"
    assert human(5_242_880) == "5.0 MB"


def test_cli():
    tmp = make_corpus()
    out = Path(tempfile.mkdtemp())
    cmd = [sys.executable, str(ROOT / "app.py"), "--cli", "scan", str(tmp),
           "--json", str(out / "r.json"), "--csv", str(out / "r.csv"), "--quiet"]
    p = subprocess.run(cmd, capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    data = json.loads((out / "r.json").read_text(encoding="utf-8"))
    assert data["dupes"] == 3, data
    assert len(data["groups"]) == 2
    g0 = data["groups"][0]
    assert g0["keep"] in g0["paths"]
    rows = (out / "r.csv").read_text(encoding="utf-8").strip().splitlines()
    assert rows[0].startswith("set,size_bytes"), rows[0]
    assert sum(1 for r in rows[1:] if ",keep," in r) == 2, rows
    print(f"       cli ok: {len(rows)-1} rows, wasted={human(data['wasted_bytes'])}")


def test_cli_apply_dry():
    """--apply without --yes must not delete anything."""
    tmp = make_corpus()
    before = sorted(p.name for p in tmp.rglob("*") if p.is_file())
    cmd = [sys.executable, str(ROOT / "app.py"), "--cli", "scan", str(tmp),
           "--keep", "keep-newest", "--apply", "--quiet"]
    p = subprocess.run(cmd, capture_output=True, text=True, input="n\n", timeout=120)
    after = sorted(p.name for p in tmp.rglob("*") if p.is_file())
    assert before == after, "dry run deleted files"
    assert p.returncode == 0


def test_cli_apply_real():
    """--apply --yes --permanent on a throwaway corpus must delete exactly the losers."""
    tmp = make_corpus()
    cmd = [sys.executable, str(ROOT / "app.py"), "--cli", "scan", str(tmp),
           "--keep", "keep-shortest", "--apply", "--yes", "--permanent", "--quiet"]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stderr
    kept = tmp / "a" / "photo.jpg"
    assert kept.exists(), "keeper was deleted"
    assert not (tmp / "b" / "photo copy.jpg").exists()
    assert not (tmp / "deep" / "c" / "photo backup.jpg").exists()
    assert not (tmp / "b" / "doc (1).pdf").exists()
    assert (tmp / "a" / "doc.pdf").exists()
    time.sleep(0.1)


if __name__ == "__main__":
    check("scan groups + hardlink collapse", test_groups)
    check("keep strategies", test_rules)
    check("min-size filter", test_min_size_filter)
    check("extension filter", test_extension_filter)
    check("human sizes", test_human)
    check("cli scan -> json + csv", test_cli)
    check("cli --apply without confirmation", test_cli_apply_dry)
    check("cli --apply --yes deletes losers", test_cli_apply_real)
    print(f"\n{ok} passed, {fail} failed")
    sys.exit(1 if fail else 0)
