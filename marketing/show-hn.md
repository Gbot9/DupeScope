# Show HN

**Title (pick one, keep it under 80 chars):**

1. `Show HN: {{NAME}} – 10 MB portable duplicate-file finder for Windows`
2. `Show HN: I got tired of duplicate-finder apps that want a subscription`
3. `Show HN: {{NAME}} – byte-exact duplicate finder with JSON output`

**URL:** {{REPO_URL}}

**Text (post as first comment):**

I keep hitting the same problem: a 2 TB drive that is somehow 30% duplicate photos, and every
tool that can find them is either a $30/year app with a driver, or a 40-tab power tool that
I have to re-learn every time.

So I built the small version. {{NAME}} is a single portable exe:

- Point it at a folder, it lists every set of **byte-identical** files sorted by how much space
  they waste.
- Every delete goes to the **Recycle Bin** (permanent delete is a separate flag).
- The GUI shows you exactly which copy survives *before* you confirm.
- There is a CLI with stable JSON/CSV output because I wanted to script it.

How it finds duplicates, since that is the only interesting part: bucket by exact byte size
(a unique size is never opened), then hash head+tail 64 KiB with BLAKE2b, then full BLAKE2b-128
only for sets that still collide. Files ≤128 KiB are covered by the first window alone, so they
are hashed in a single pass. Hardlinks are collapsed by file index - deleting a second hardlink
frees zero bytes, and a naive tool will happily offer to "reclaim" 40 GB of them.

Numbers from my laptop (i5-10210U, NVMe, warm cache):

- 11,162 files / 3.5 GB of real documents: **11 s**
- 14,262 files / 7.9 GB (`C:\Windows\System32`): **45 s**, found 806 MB reclaimable
- 16,479 files / 8.1 GB (`C:\Program Files`): **81 s**

The whole thing is stdlib Python + tkinter, MIT, no network code at all (grep for `socket`,
`urllib`). It is not code-signed yet, so SmartScreen will grumble on first run - SHA256 sums
are in the release.

Things it deliberately does not do: similar-image detection, empty-folder cleanup, background
service, treemaps. Those are other tools' jobs.

Download: {{DOWNLOAD_URL}} (`{{EXE_NAME}}`, {{SIZE_MB}} MB)

Happy to answer anything about the hashing pipeline, the Recycle Bin call
(`SHFileOperationW` + verify-not-deleted), or why the first version was 9.5× slower than this one.

---

**Prep - likely questions and short answers**

- *Why not Czkawka?* They do more (similar images, broken files). This is 10 MB, one screen, JSON out of the box.
- *Why Python / why not Rust?* I wanted zero build friction and a 1-file exe. If I/O is the bottleneck, the language of the hash loop barely matters - the reads are.
- *AV flags it?* Unsigned PyInstaller binaries do that. Source + reproducible build are in the repo.
- *Does it delete without asking?* Never. GUI previews keep/delete per row; CLI needs `y` or `--yes`.
- *Mac/Linux?* The engine is portable Python; the GUI and Recycle Bin path are Windows-only.
