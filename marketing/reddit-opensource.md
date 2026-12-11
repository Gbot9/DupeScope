# r/opensource

**Title:** `Released {{NAME}} 1.0 - MIT duplicate-file finder, stdlib Python + tkinter, no third-party deps`

**Body:**

First public release of something I built for myself and cleaned up enough to publish.

**Scope discipline:** it does one thing. Find byte-identical files, show what is redundant, delete
the extras safely. Not a "PC optimizer", no bundle, no upsell.

**Why the dependency list is empty:** stdlib only. `hashlib.blake2b` for hashing, `threading` for
parallel reads, `ctypes` for the Recycle Bin (`SHFileOperationW`) and the GDI capture used in the
docs screenshot generator, `tkinter` for the UI. PyInstaller bundles it to a single 10 MB exe.

**The interesting engineering bits** (all in `src/{{SLUG}}/scanner.py`):

1. Size bucketing first - a file whose size is unique on disk is never opened. On typical drives
   this removes 80-95% of the work before the first read.
2. Head+tail digest in one open: BLAKE2b-64 over first 64 KiB and last 64 KiB. If the file is
   ≤128 KiB the windows overlap, so stage 2 is skipped entirely - this is what took the benchmark
   from 235 files/s to 2,230 files/s.
3. Full BLAKE2b-128 only for sets that still collide after stage 2.
4. Hardlink collapse by `(st_dev, st_ino)`. Two names for the same bytes are one file; deleting
   the second name frees nothing, and reporting it as "reclaimable" is a lie users notice.
   (Windows quirk: `DirEntry.stat()` leaves `st_ino` at 0, so we pay for a real `os.stat`.)

**Correctness approach:** `tests/test_scanner.py` builds a corpus with three copies of a file, a
same-size-different-content pair, sub-4 KB duplicates, and a hardlink pair, then asserts exact
group counts, wasted bytes, hardlink collapse, every `--keep` strategy, JSON/CSV shape, and that
`--apply` without `--yes` deletes nothing. 8/8 pass on Windows 10 and in CI
(`windows-latest`).

**Packaging automation**, because release chores are where projects die:
`automation\publish.ps1` does repo create/edit → commit → push → build → tag → release upload with
`-DryRun` support, and `.github/workflows/release.yml` rebuilds the exe from a tag on a clean
runner and attaches it. `build.ps1 -Console` gives a debug binary.

Known gaps I am not hiding: unsigned binary, no similar-image mode, no dark theme, no installer.

Repo: {{REPO_URL}} · Release: {{DOWNLOAD_URL}}

Issues with benchmark numbers from your own hardware are the most welcome PR-of-sorts. Roadmap is
in `ROADMAP.md` and it is short on purpose.
