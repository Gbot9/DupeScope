# dev.to / Medium article (evergreen SEO)

**Title options:**
- `How a duplicate-file finder actually works (and why the naive version is 9× slower)`
- `I made duplicate detection 9.5× faster by deleting code`
- `Size buckets, BLAKE2b, and hardlinks: the three things that decide duplicate-finder speed`

**Tags:** windows, python, performance, opensource

---

Every duplicate finder looks the same from the outside: point at folder, get list. The difference
between "40 minutes on my drive" and "40 seconds" is three decisions.

## 1. Never hash a file whose size is unique

Step zero is not hashing - it is a `stat`. Two files cannot be identical if their byte lengths
differ, so the first pass builds `{size: [paths]}` and drops every key with a single path.

On a typical `Documents` folder that eliminates 80-95% of files before a single `open()`.
On my 11,162-file workspace, 4,632 files survived the size filter and only 570 needed hashing.
You cannot optimise I/O you never perform.

```python
by_size = {}
for path, st in walk(root):
    by_size.setdefault(st.st_size, []).append(path)
candidates = {s: p for s, p in by_size.items() if len(p) > 1}
```

## 2. One open per file, and make the first digest count

The naive version reads the first 64 KiB for a "quick" hash, then reopens and reads the whole file
for the "full" hash. That is two opens and up to two full passes over the same bytes.

Better: hash **head and tail** in one open. If the file is small enough that those two windows
overlap (≤128 KiB with 64 KiB windows), you have already covered every byte, so the digest *is*
the full-content digest and stage 2 is unnecessary.

```python
with open(path, "rb", buffering=0) as fh:
    head = fh.read(64 * 1024)
    h.update(len(head).to_bytes(8, "little")); h.update(head)
    if size > 64 * 1024:
        fh.seek(max(64 * 1024, size - 64 * 1024))
        h.update(fh.read(64 * 1024))
```

That single change took my benchmark from **235 files/s to 2,230 files/s** - about 9.5× - on a
corpus dominated by 32 KiB files. Same correctness, same digest stability, half the reads.

## 3. Collapse hardlinks before you claim anything

Windows hardlinks and junctions break the naive "same content = duplicate" logic: two paths, one
file index, zero bytes freed by deleting either. Tools that skip this step report fantasy
reclaimable numbers, and users notice when the "2 GB reclaimed" leaves `C:` unchanged.

```python
key = (st.st_dev, st.st_ino)          # same file behind two names
```

Windows-specific trap: `os.DirEntry.stat()` leaves `st_ino` at **0**, so hardlink collapsing
silently does nothing unless you pay for a real `os.stat(path)` per file. That is one extra
syscall - 0.75 s across 6,500 files here - and it is the difference between a correct number and a
lie.

Because directory walk order is not deterministic, pick the *shortest* path as the representative
rather than "whichever was seen first", otherwise the same folder produces different keepers on
different runs.

## The result

{{NAME}} ({{PLATFORM}}, MIT) implements those three ideas plus a Recycle-Bin-only delete path and
a JSON/CSV report:

{{BENCH_TABLE}}

Download: {{DOWNLOAD_URL}} · Source: {{REPO_URL}}

If you are building your own: measure files/s *and* MB/s, benchmark warm and cold cache, and
always test a folder full of same-size-different-content files. That is the case that catches bad
pipelines - and the one my tests hammer hardest.

---

**Canonical URL note:** post this on dev.to, then link the GitHub repo in the first paragraph.
Update `{{VERSION}}` references via `automation\marketing.ps1` rather than editing by hand.
