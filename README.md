<div align="center">

<img src="docs/icon.png" width="96" alt="DupeScope icon">

# DupeScope

**Find duplicate files in seconds. Keep one copy. Reclaim the space.**

[![Download](https://img.shields.io/badge/download-DupeScope.exe-0e7490?style=for-the-badge&logo=windows&logoColor=white)](../../releases/latest)
[![Version](https://img.shields.io/badge/version-1.0.1-blue)](../../releases)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011%20x64-lightgrey)](#requirements)
[![No telemetry](https://img.shields.io/badge/telemetry-none-success)](#privacy)

A 10 MB portable exe. No installer, no account, no ads, no telemetry. Point it at a folder,
get a byte-exact list of duplicate files, delete the extras to the Recycle Bin, undo if you
change your mind.

<img src="docs/screenshot.png" alt="DupeScope screenshot showing duplicate sets, reclaimable space, and keep/delete preview" width="880">

</div>

---

## Why this exists

Most "disk cleaner" apps want $30/year and add a driver. Most free duplicate finders are
either a 40-tab power tool or a Rust app you have to compile. DupeScope does one job:

1. **Scan** a folder (or a whole drive).
2. **See** every set of identical files, sorted by how much space they waste.
3. **Delete** the extras - to the Recycle Bin, with a preview of exactly what goes.

Three clicks. If you want to script it, the same engine is a CLI with JSON output.

---

## Install

| Option | How |
|---|---|
| **Portable (recommended)** | Grab `DupeScope.exe` from [Releases](../../releases/latest) and run it. Nothing is installed. |
| **Zip + checksums** | `DupeScope-1.0.1-win64.zip` + `SHA256SUMS.txt` in the same release. |
| **From source** | `git clone`, then `.\build.ps1` (needs Python 3.10+ and PyInstaller). |

Verify what you downloaded:

```powershell
Get-FileHash .\DupeScope.exe -Algorithm SHA256
# compare with SHA256SUMS.txt in the release
```

**SmartScreen:** the exe is not yet code-signed, so Windows may show *"Windows protected your PC"*.
Click **More info → Run anyway**, or check the SHA256 above first. Signing costs a yearly
certificate fee that this project does not have yet - see [ROADMAP.md](ROADMAP.md).

### Requirements

Windows 10 1809+ or Windows 11, x64. No .NET, no Visual C++ redistributable, no admin rights.
The exe is a self-contained PyInstaller bundle (CPython + tkinter inside).

---

## Quick start

**GUI**

1. Run `DupeScope.exe`.
2. Paste or browse to a folder - start with something safe like `D:\Photos` or your Downloads.
3. Hit **Scan**. Then **Auto-select → keep-newest** (or any rule) and **Delete selected**.

Anything you delete lands in the Recycle Bin, so `Ctrl+Z` in Explorer still works.

**CLI**

```powershell
# report only - nothing is touched
DupeScope.exe --cli scan "D:\Photos" --json report.json

# see the plan, then decide
DupeScope.exe --cli scan "D:\Photos" --keep keep-newest --csv plan.csv

# actually reclaim space (Recycle Bin, undoable)
DupeScope.exe --cli scan "D:\Photos" --keep keep-newest --apply --yes

# nightly job: bigger than 1 MB, only media, permanent delete, quiet
DupeScope.exe --cli scan "E:\Media" --min-size 1MB --ext .mp4,.mkv --keep keep-longest --apply --yes --permanent --quiet
```

Exit codes: `0` success, `1` error, `2` usage. JSON schema is stable - see
[`docs/json-schema.md`](docs/json-schema.md).

---

## Measured performance

Benchmarked on the machine this was built on - **i5-10210U (4C/8T), 24 GB RAM, NVMe SSD,
Windows 10 19045**, warm cache, default settings, version 1.0.0:

| Target | Files | Size | Time | Rate | Duplicate sets found | Reclaimable |
|---|---:|---:|---:|---:|---:|---:|
| Synthetic corpus (32 KB files, 1,500 dupes) | 6,500 | 203 MB | **2.9 s** | 2,230 files/s | 1,500 | 46.10 MB |
| `Documents\` (real mixed workspace) | 11,162 | 3.5 GB | **11.0 s** | 1,013 files/s | 375 | 31.6 MB |
| `C:\Windows\System32` | 14,262 | 7.9 GB | **45.0 s** | 317 files/s | 487 | 805.7 MB |
| `C:\Program Files` | 16,479 | 8.1 GB | **81.3 s** | 203 files/s | 565 | 345.2 MB |

Throughput is I/O bound, not CPU bound: the scan only ever reads files that share an exact
byte size with at least one other file, and small files (≤128 KB) are hashed in a single
pass. Reproduce with `python tests/bench.py <folder>`.

**What it does not do:** cloud/network paths are supported but slow (SMB round-trips), and
files locked by another process are skipped and reported, not forced.

---

## How it decides two files are identical

No "looks similar", no fuzzy matching - byte-exact or nothing:

1. **Size buckets.** Files are grouped by exact byte length. A unique size can never be a
   duplicate, so it is never opened.
2. **Head + tail digest** (BLAKE2b-64 over the first 64 KiB and last 64 KiB of every
   candidate, one open per file).
3. **Full hash** (BLAKE2b-128 over the whole file) only for sets that still collide.
4. **Hardlink collapse.** Two paths pointing at the same file index are one file, not a
   duplicate - deleting one frees zero bytes, so they are merged and the shortest path wins.

The digest is content-derived; no filename, timestamp or EXIF heuristics are involved.

---

## Safety model

Deleting files is the scary part, so the design is deliberately boring:

- **Recycle Bin by default.** `--permanent` is opt-in and hidden behind an extra flag.
- **Preview before action.** The GUI marks every row `keep` or `delete` *before* you confirm;
  the CLI prints the plan and waits for `y` unless you pass `--yes`.
- **One keeper per set, always.** The strategy decides which copy survives - never "delete all".
- **Hardlink aware.** Never offers to delete a second name for the same bytes.
- **Audit trail.** `--csv` writes one row per path with the action taken, so you can diff
  before/after or hand it to a colleague.
- **Read-only by default.** Scanning never modifies anything, not even timestamps.

---

## CLI reference

```
DupeScope.exe --cli scan PATH [options]

  --min-size 4MB      ignore files below this size (default 4 KB)
  --ext .jpg,.png     restrict to these extensions
  --hidden            include hidden and system files
  --follow            follow junctions/symlinks
  --threads N         hashing threads (default: min(16, 2 x CPU))
  --keep STRATEGY     keep-oldest | keep-newest | keep-shortest | keep-longest | keep-first
  --json FILE         full machine-readable report
  --csv FILE          one row per path: set,size_bytes,blake2b,action,path
  --apply             delete the planned losers
  --permanent         with --apply: skip the Recycle Bin
  --yes               no confirmation prompt
  --top N             rows to print (default 10)
  --quiet             no progress output
```

---

## FAQ

**Is the exe safe / why does my antivirus complain?**
Unsigned PyInstaller binaries trip heuristic engines fairly often (packed-Python signature).
The full source is in this repo, the build is one command, and every release ships SHA256
sums. If a scanner still complains, run `python app.py` from source - it is the same code.

**Does it phone home?**
No network code exists in the binary. No telemetry, no update check, no analytics. Search the
source for `socket`, `urllib`, `requests` - you will not find any.

**Why not just use Czkawka / dupeGuru / WizTree?**
They are good. This is a smaller, faster-to-grok tool: one screen, Recycle Bin by default,
stable JSON for scripts, 10 MB portable. If you need similar-image detection, empty-folder
cleanup, or a treemap, those projects do more than this one does.

**Will it delete my photos?**
Only the copies you confirm. Use `--keep keep-oldest` for photo libraries, run a dry run
first (`--csv`), and remember the Recycle Bin is your undo button.

**Can I scan a whole drive?**
Yes - `DupeScope.exe --cli scan C:\ --min-size 1MB` is the sane default; scanning everything
under `C:\` with `--min-size 0` will spend a long time in `WinSxS`.

---

**How are the screenshots made?**`n`n`docs/screenshot.png` is rendered straight from the running window with `PrintWindow` into an offscreen bitmap - it is never a screen capture, so it cannot contain anything but the app itself. Regenerate with `python assets\shot.py --exe --demo`; `tests/test_capture_safety.py` enforces that.`n`n## Privacy

Local only. Your file names never leave the machine; there is no server to send them to.

## Contributing

Issues and PRs welcome. Useful before/after benchmarks from your own hardware are the most
valuable contribution - see `tests/bench.py` and drop the numbers in a PR.

## License

MIT - see [LICENSE](LICENSE).
