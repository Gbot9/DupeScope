# X / Mastodon thread

**1/**
Your Downloads folder is 40% the same file, saved twice.
{{NAME}} finds every byte-identical copy in seconds.
Free, 10 MB, one exe, no installer, no account, no telemetry.
{{DOWNLOAD_URL}}

**2/**
How it works (the only part that matters):
1. bucket files by exact byte size - a unique size is never opened
2. HEAD + TAIL 64 KiB → BLAKE2b-64 (one open per file)
3. full BLAKE2b-128 only when step 2 still collides
4. ≤128 KiB files are done after step 2 - single pass

**3/**
Measured on an i5-10210U + NVMe, warm cache:
· 11k files / 3.5 GB → 11 s
· 16k files / 8.1 GB (Program Files) → 81 s
· found 806 MB of dupes inside C:\Windows\System32, which was not on my bingo card

**4/**
The safety rules I refused to compromise on:
· every delete goes to the Recycle Bin (permanent is a separate flag)
· one keeper per set, always - previewed before you confirm
· hardlinks collapsed by file index, so it never "reclaims" bytes that deleting would not free

**5/**
It is also a CLI, because I wanted to script it:
`{{EXE_NAME}} --cli scan D:\Photos --keep keep-newest --json report.json`
stable JSON, one CSV row per path with action=keep|delete.
MIT, source + build in the repo → {{REPO_URL}}

**Alt single post (for a screenshot-first account):**

screenshot + caption:
"Found 3 copies of every holiday video, deleted 2, kept the shortest path, undo still available.
{{NAME}} - free, portable, 10 MB. {{DOWNLOAD_URL}}"

**Hashtags (Mastodon / LinkedIn):** #Windows11 #OpenSource #DevTools #Python #Storage
