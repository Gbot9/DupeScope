# Changelog

All notable changes to this project. Format follows [Keep a Changelog](https://keepachangelog.com);
versions follow [SemVer](https://semver.org).

## [1.0.1] - 2026-12-10

### Fixed
- CLI is now synchronous. The exe is built as a console-subsystem binary, so callers get real exit
  codes and can rely on --json/--csv files existing when the process returns; the GUI hides the
  inherited console window on start. Previously (windowed build) a shell could continue before the
  scan finished, which made --apply in scripts racy.
- mt_speed() printed "585 B files/s" instead of "585 files/s".

### Changed
- Binary grew ~10% (console subsystem keeps the console host linked); no functional difference for
  GUI users beyond the console window being hidden rather than absent.
## [1.0.0] - 2026-12-10

First public release. Windows 10/11 x64, portable single file.

### Added
- GUI (tkinter, no runtime deps): folder picker, min-size filter, hidden-file and
  extension filters, duplicate sets sorted by reclaimable bytes, per-set keep/delete
  preview, click-to-toggle selection, "Auto-select" strategies, CSV export.
- CLI (`--cli scan`): `--json` report, `--csv` audit, `--keep` strategies, `--apply`
  with confirmation, `--permanent` opt-in, `--min-size`, `--ext`, `--hidden`, `--follow`,
  `--threads`, `--top`, `--quiet`.
- Engine: exact-size bucketing → head+tail BLAKE2b-64 → full BLAKE2b-128; single-pass
  hashing for files ≤128 KiB; hardlink collapse by volume-relative file index.
- Safety: Recycle Bin by default via `SHFileOperationW`, one keeper per set guaranteed,
  lock/permission failures reported per file instead of aborting.
- Packaging: PyInstaller onefile build (10.0 MB), embedded icon, version resource,
  `SHA256SUMS.txt`, portable zip.

### Known limitations
- Not code-signed: SmartScreen requires "More info → Run anyway" on first run.
- No similar-image or empty-folder detection (see [ROADMAP.md](ROADMAP.md)).
- Reparse points are not traversed unless `--follow` is passed.
- Very large single files (>4 GB) are hashed in full; no USN fast path yet.

[1.0.0]: ../../releases/tag/v1.0.0
