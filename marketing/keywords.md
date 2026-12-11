# Keywords and discovery plan

## Primary search intents (what people type)

| Intent | Query | Where we should rank | How |
|---|---|---|---|
| Tool discovery | `duplicate file finder windows` | GitHub search, Google | repo topics + README H1/include lines |
| Alternative shopping | `czkawka alternative`, `dupeguru alternative` | Google, AlternativeTo | comparison paragraph in README + list PRs |
| Scripting | `duplicate file finder command line windows`, `find duplicate files powershell` | Google, Stack Overflow links | CLI section + JSON schema doc |
| Problem-first | `why is my C drive full`, `delete duplicate photos windows` | Reddit, blog | Reddit posts + dev.to article |
| Portable niche | `portable duplicate finder no install` | Portable Freeware, Google | "portable" in tagline/description |

## GitHub topics chosen (and why)

`duplicate-files` `disk-space` `disk-cleanup` `windows` `windows-11` `cli` `tkinter` `portable`
`file-management` `storage-tools`

- `duplicate-files` / `disk-cleanup` are the two topics people actually browse.
- `windows-11` catches OS-version filtered search.
- `cli` + `tkinter` tell the source-reader what the stack is before they clone.
- `storage-tools` is the broader shelf; `portable` covers the no-install crowd.

Adding more than ~12 topics dilutes relevance - keep it at 10-12.

## Repo description (160 char limit - already set by publish.ps1)

> Free portable Windows duplicate-file finder: byte-exact matching, Recycle Bin safety, JSON/CSV
> reports, no installer and no telemetry.

## README SEO rules that actually matter

1. H1 is the exact tool name; the first sentence contains `duplicate files` + `Windows` + `free`
   (people skim the rendered page, crawlers read the first 200 words).
2. One section per high-intent phrase: "duplicate file finder", "command line", "why is my drive
   full", "Czkawka alternative".
3. Keep the comparison honest - naming competitors in a factual table earns the "alternative"
   queries without looking spammy.
4. Every release gets real release notes (Google indexes them) and an asset named
   `{{NAME}}-{{VERSION}}-win64.zip` (version in filename = versioned queries).
5. Link the release, not a redirect; `releases/latest` is relative and owner-agnostic.

## Content calendar after launch

| Week | Piece | Target query |
|---|---|---|
| 1 | Show HN + 4 subreddits | discovery |
| 2 | dev.to article: hashing pipeline | `find duplicate files python`, `blake2b` |
| 3 | "Why cleaning up 2 TB found only 300 GB" post with real numbers | problem-first |
| 4 | Comparison page: {{NAME}} vs Czkawka vs dupeGuru vs WizTree | alternative shopping |
| 6 | Video: 90 s screen recording, no voiceover | YouTube search |
| 8 | "How I cut scan time 9.5×" engineering post | developer audience |

## Signals to watch (and what they mean)

| Signal | Good | Bad -> action |
|---|---|---|
| Stars/hour after HN | > 20/h | < 2/h: title or first screen is the problem |
| Release download:star ratio | 5:1 to 20:1 | > 50:1 means people download and never look at source (fine) or bounce (check AV flags) |
| Issues in week 1 | "it found X" reports | "SmartScreen blocked it" -> prioritise code signing |
| Reddit upvote ratio | > 85% | < 70% -> tone reads like an ad; rewrite as story |

Track weekly in a plain CSV; do not install an analytics service for a repo.
