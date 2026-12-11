# r/software

**Title:** `{{NAME}} – open-source, portable duplicate file finder for Windows (no installer, no telemetry)`

**Body:**

I wanted a duplicate finder that does not install anything, does not nag, and does not want an
account. Could not find one I liked, so here is mine - MIT licensed, single 10 MB exe.

What it does:

- Scans a folder, lists every set of byte-identical files, sorted by reclaimable space
- Click a set, it shows which copy is kept and which are deleted (rule-based: keep newest, oldest,
  shortest path, etc.)
- Deletes to the **Recycle Bin**, so Explorer's undo still works
- CLI for scripting: `{{NAME}}.exe --cli scan D:\Photos --json report.json`

What it does not do: no similar-image matching, no treemap, no background service, no driver,
no network code at all.

Honest limits: unsigned exe, so SmartScreen warns once. 2 TB scan is not instant - it is I/O
bound (~200-1,000 files/s depending on disk and file sizes).

Measured on i5-10210U + NVMe:
- 11k files / 3.5 GB: 11 s
- 16k files / 8.1 GB (Program Files): 81 s

Repo + download (source is right there, build is `.\build.ps1`):
{{REPO_URL}}
Direct exe: {{DOWNLOAD_URL}}

Feedback welcome - especially "it found X GB on my drive" numbers and any folder where it
chokes.

---

**First comment to post yourself (context, avoids the "ad" smell):**

Two implementation notes people always ask about:

1. It never hashes a file whose size is unique on disk - that alone skips 80-95% of files on a
   normal drive.
2. Hardlinks are collapsed by file index, so it will not offer to "reclaim" 40 GB that deleting
   would not actually free.
