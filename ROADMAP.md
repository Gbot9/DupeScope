# Roadmap

Voted-in-Issues order, not promises. Version 1.0.0 is deliberately small.

## 1.1 - trust and polish
- [ ] Code signing (OV/EV certificate) so SmartScreen stops warning
- [ ] `--encoding` aware CSV export for Excel on non-English Windows
- [ ] Remember last folder + options between runs (`%LOCALAPPDATA%\DupeScope\config.json`)
- [ ] Keyboard-first table navigation (space toggles, arrows move, Enter reveals in Explorer)

## 1.2 - fewer false starts
- [ ] Empty-file and empty-folder cleanup (opt-in; 0-byte files are excluded today)
- [ ] Exclude patterns (`--exclude "*/node_modules/*"`, `--exclude-glob "*.dll"`)
- [ ] "Re-check after delete" pass: rescans the surviving keepers to prove nothing was lost
- [ ] Progress ETA based on measured throughput, not file count

## 1.3 - power features (only if 1.1/1.2 land)
- [ ] Similar-image detection (perceptual hash, opt-in, never auto-deletes)
- [ ] Multi-root compare mode (`A:\` vs `B:\` backup drift report)
- [ ] NTFS-aware fast path using the USN journal for re-scans
- [ ] Winget manifest (`winget install DupeScope`)

## Explicitly not planned
- Installer, background service, driver, tray agent
- Cloud/network sync
- Telemetry, accounts, ads, "pro" upsell
- Auto-delete without confirmation, in any mode
