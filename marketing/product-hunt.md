# Product Hunt

**Name:** {{NAME}}

**Tagline (60 char max):**
`Byte-exact duplicate finder. 10 MB, portable, Recycle Bin safe.`

**Topics:** Developer Tools · Windows · Open Source · Productivity

**Description (260 char max):**
{{NAME}} scans a folder, lists every set of byte-identical files sorted by wasted space, and
deletes the extras to the Recycle Bin. One 10 MB exe, no installer, no telemetry, JSON/CSV output
for scripts. MIT.

**Full description (gallery text):**

### The problem
Every Windows drive collects duplicates: `Holiday.mp4`, `Holiday (1).mp4`, `Holiday - Copy.mp4`.
Cleaner apps that find them want a subscription and add a driver. Power tools that can find them
make you learn 40 tabs.

### The tool
{{NAME}} is one screen:

1. Pick a folder
2. Scan - duplicate sets appear, sorted by how much space they waste
3. Auto-select a keep rule → Delete selected → files go to the Recycle Bin

### Why people keep it installed
- **10 MB, portable.** Runs from a USB stick, installs nothing, leaves nothing behind.
- **Recycle Bin by default.** Wrong click? Explorer undo still works.
- **Byte-exact.** BLAKE2b, no filename heuristics, no "similar image" guessing.
- **Scriptable.** `--cli scan PATH --json report.json --keep keep-newest --apply`.
- **No network code.** Grep the source: no telemetry, no update check, no analytics.

### Numbers
11,162 files / 3.5 GB → 11 s. 16,479 files / 8.1 GB → 81 s. (i5-10210U, NVMe, warm cache.)

### Who it is for
Anyone with a full drive: photographers with three backup copies, devs with duplicate
`node_modules` snapshots, hoarders reconciling two NAS mirrors.

**First comment (maker comment):**

I built this after deleting a folder of 2023 photos that turned out to be the only copy of 40
images - and then finding out my "cleaner" had been happily listing hardlinks as duplicates. So
this one never deletes without showing you exactly which copy survives, and it collapses hardlinks
before it counts anything. Happy to answer questions about the hashing pipeline or the Recycle Bin
call. Source: {{REPO_URL}}

**Gallery assets (in order):**
1. `docs/screenshot.png` - main window, sets + reclaimable total
2. CLI terminal capture: `{{NAME}}.exe --cli scan D:\Photos --json report.json`
3. `docs/icon.png` on a plain background
4. Benchmarks table image (render `marketing/out/LINKS.md` table)
5. "Safety model" card: preview → Recycle Bin → undo

**Hunter DM template:**

Hey - launching {{NAME}} on PH on {{DATE}}: a 10 MB portable duplicate finder for Windows, MIT,
Recycle-Bin-safe, JSON output for scripting. Happy to send you an early build if you want to try
it before it goes live.
