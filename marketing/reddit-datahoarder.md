# r/DataHoarder

**Title:** `{{NAME}} - byte-exact duplicate finder with JSON/CSV output, built for big folders (open source, MIT)`

**Body:**

Hoarders have a different problem than "clean my PC": 3 copies of the same 40 GB remux across
two drives, and no tolerance for a tool that guesses by filename or "similarity".

{{NAME}} is byte-exact, scriptable, and exports an audit trail:

```
{{NAME}}.exe --cli scan E:\Media --min-size 100MB --json dupes.json --csv plan.csv
```

What you get:

- `groups[]` with BLAKE2b-128 digest per set, every path, and the keeper the strategy picked
- one CSV row per path with `action=keep|delete`, so you can review in Excel before anything moves
- `--apply` deletes to the Recycle Bin; `--permanent` exists but is opt-in
- `--keep keep-shortest` is the sane default for mirrored libraries (keeps the canonical path,
  deletes the backup copy)
- exit codes and stable JSON -> cron/Task Scheduler friendly

Pipeline: size buckets → head+tail BLAKE2b-64 → full BLAKE2b-128 for collisions. Unique sizes are
never opened. Hardlinks are collapsed by file index, so a dedupe'd drive does not produce phantom
"reclaimable" numbers.

Measured (i5-10210U, NVMe, warm cache, default settings): 16,479 files / 8.1 GB in 81 s. Pure
throughput is disk-bound; on a spinning array expect file-count-bound behaviour (~150-200
files/s), not byte-bound.

Caveats, honestly:

- No similar-image or video perceptual matching (that is Czkawka's lane, and it is good at it)
- Network paths work but each stat is an SMB round-trip - scan local, then reconcile
- Not signed; SmartScreen warns once

{{DOWNLOAD_URL}} · {{REPO_URL}}

I would rather have five people tell me "it found 1.2 TB on my NAS mount but took 6 hours" than
one "looks nice". Numbers and pathological folders are the useful feedback.

---

**Optional follow-up comment (invites the numbers you want):**

If you post your before/after, include: file count, total size, disk type (NVMe/SATA/HDD/SMB),
and whether the cache was warm. `python tests\bench.py <folder>` prints exactly that table.
