# r/Windows11

**Title:** `Free portable duplicate-file finder for Windows 11 - no installer, Recycle Bin safe (open source)`

**Body:**

Windows 11 still ships no duplicate finder, and the Store ones either cost money or bundle a
"PC optimizer". So: {{NAME}}, a single exe, nothing to install, nothing running in the
background afterwards.

**What it looks like:** {{REPO_URL}}/blob/main/docs/screenshot.png

Three-step use:

1. Drop the folder path in (or Browse).
2. Scan - it groups byte-identical files and shows total reclaimable space at the bottom.
3. Auto-select with a rule (keep newest / oldest / shortest path) → Delete selected → files go
   to the Recycle Bin.

Details that matter on Win11:

- No admin rights needed, no service, no scheduled task
- Long paths (>260 chars) handled via `\\?\` prefixing - it does not silently skip your deep
  photo folders
- Hidden/system files excluded by default (`Include hidden` is a checkbox)
- Hardlinks/junctions are not double-counted
- Dark-ish header, but light body - if you want a real dark theme, say so and I will add it

Numbers on my machine (i5-10210U + NVMe): 11k files / 3.5 GB in 11 s; `C:\Program Files`
(16k files, 8.1 GB) in 81 s.

Download: {{DOWNLOAD_URL}} · Source: {{REPO_URL}}

Unsigned exe, so SmartScreen will show "More info → Run anyway" once. SHA256 is in the release.

If it finds nothing on your drive, tell me which folder and I will take it as a bug report.

---

**Comment replies worth having ready:**

- *"Does it delete without warning?"* No - preview per row first, and Recycle Bin by default.
- *"Why not just use TreeSize/WizTree?"* Those answer "what is big". This answers "what is
  redundant". Different question.
- *"Store app?"* Not yet - store packaging costs money and adds a Microsoft review loop.
