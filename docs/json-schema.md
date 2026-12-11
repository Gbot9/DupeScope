# DupeScope JSON report schema (v1)

Written by `--json FILE` and by the GUI's *Export CSV* sibling command. Stable for the 1.x
line: new keys may appear, existing keys do not change type or meaning.

```json
{
  "version": "1.0.0",
  "root": "D:\\Photos",
  "keep": "keep-newest",
  "files_seen": 214338,
  "bytes_seen": 1284000000000,
  "dupes": 1874,
  "wasted_bytes": 42949017600,
  "seconds": 95.612,
  "groups": [
    {
      "size": 12582912,
      "digest": "3ab9c7715f0c9e2d4b6a8f1e0c3d5a7b",
      "keep": "D:\\Photos\\2023\\IMG_4021.jpg",
      "paths": [
        "D:\\Photos\\IMG_4021.jpg",
        "D:\\Photos\\2023\\IMG_4021.jpg",
        "D:\\Photos\\OneDrive\\Camera Roll\\IMG_4021.jpg"
      ],
      "wasted_bytes": 25165824
    }
  ],
  "errors": [
    { "path": "D:\\Photos\\locked.pst", "error": "PermissionError(13, 'Access is denied')" }
  ]
}
```

## Fields

| Field | Type | Meaning |
|---|---|---|
| `version` | string | DupeScope version that produced the file |
| `root` | string | absolute path that was scanned |
| `keep` | string | strategy used to pick `keep` within each group |
| `files_seen` | int | regular files indexed (after hardlink collapse, before hashing) |
| `bytes_seen` | int | total bytes of those files |
| `dupes` | int | number of redundant files (sum of `group.paths.length - 1`) |
| `wasted_bytes` | int | bytes reclaimable if every non-kept path is deleted |
| `seconds` | float | wall-clock scan duration |
| `groups[]` | array | duplicate sets, sorted by `wasted_bytes` descending |
| `groups[].size` | int | file size in bytes (identical for every path in the group) |
| `groups[].digest` | string | BLAKE2b-128 hex of the file content |
| `groups[].keep` | string | the path the active strategy keeps |
| `groups[].paths` | string[] | every copy, sorted by path length then name |
| `groups[].wasted_bytes` | int | `size * (paths.length - 1)` |
| `errors[]` | array | `{path, error}` for anything unreadable |

## Guarantees

- Paths inside a group are byte-identical. `digest` is reproducible across machines for the
  same content.
- `keep` is always a member of `paths`.
- Deleting every path except `keep` frees exactly `wasted_bytes` (accounting for hardlinks,
  which are collapsed before grouping).

## Exit codes

| Code | Meaning |
|---|---|
| 0 | scan completed (duplicates found or not - both are success) |
| 1 | fatal error (bad path, unwritable output file) |
| 2 | usage error |
