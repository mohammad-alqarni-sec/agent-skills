---
name: browser-bookmark-curator
description: >-
  Organize, deduplicate and clean desktop browser bookmarks (Firefox, Chrome,
  Edge, Brave, Vivaldi) without losing links, and optionally keep them tidy with
  a weekly scheduled job that files newly saved bookmarks into existing folders.
  Use when the user asks to organize, clean up, sort, deduplicate or categorize
  bookmarks, or to automate weekly bookmark tidying. Backup first, never writes
  while the browser is open, folders at most two levels deep.
license: MIT
compatibility: >-
  Python 3.8+ (standard library only). Windows, macOS, Linux. Works with any
  agent that supports Agent Skills. Weekly mode needs Firefox and a command-line
  agent that can run one non-interactive prompt.
metadata:
  author: "mohammad-alqarni-sec"
  version: "1.1.0"
---

# Browser Bookmark Curator

## Step 0: ask which mode

Before anything else, ask the user exactly one question:

> **Organize your bookmarks once now, or set up a weekly automatic tidy-up?**

- **Once now** → Mode 1.
- **Weekly** → Mode 2. If their bookmarks are still a mess, suggest running Mode 1 first, because
  the weekly job only files new bookmarks into folders that already exist.

## Rules that always apply

1. **Read from a copy.** Never open a live `places.sqlite` directly. The scripts copy it (plus `-wal`/`-shm`) to a temp folder.
2. **Never write while the browser is open, and never close it yourself.** Ask the user to close it.
3. **Backup before every write**, apply in one transaction, then run `verify`.
4. **Don't over-categorize.** 1–3 pinned links and 5–8 folders on the toolbar. Maximum depth 2
   (`Folder / Subfolder`). File into an existing folder first. A subfolder needs at least 2–3 links
   on one clearly distinct sub-topic. No single-link folders.
5. **Hands off secrets.** Never read `logins.json`, `cookies.sqlite`, `key4.db` or Chromium `Login Data`.

Schemas, profile paths and write invariants: [references/browser-schemas.md](references/browser-schemas.md).

## Mode 1: organize once

1. **Find the profile.** `python scripts/inspect_bookmarks.py discover`. If several browsers have bookmarks, ask which one.
2. **Scan.** `python scripts/inspect_bookmarks.py inspect --input "<store>" --snapshot snapshot.json`
   reports totals, duplicates, tracking parameters (`utm_*`, `gclid`, ...) and empty folders.
3. **Propose.** Show the folder tree, the pins, shortened titles, and every deletion candidate
   (duplicates, default browser links, expired one-off links). Ask about folder language.
   **Wait for approval.** Change nothing before it.
4. **Dry run** the change on a scratch copy and run `verify` on it.
5. **Gate.** Ask the user to close the browser. Then
   `python scripts/inspect_bookmarks.py diff --old snapshot.json --new "<store>"` and fit any bookmark saved since step 2 into the plan.
6. **Apply** with a timestamped backup (`places-backup-YYYYMMDD-HHMMSS.sqlite`, or a copy of Chromium `Bookmarks`), following the invariants in the reference.
7. **Verify.** `python scripts/inspect_bookmarks.py verify --input "<store>" --expected-links <N>` must exit `0`.
   Report: links before/after, folders, what was removed, backup path.

## Mode 2: weekly tidy-up (Firefox)

What the job does every week (default Friday 16:00, local time):

1. If Firefox is open it waits, retrying every 30 minutes until 23:59. It never closes Firefox.
2. It looks for **loose bookmarks**: links saved directly on the toolbar or in Other Bookmarks, except the pinned ones. If there are none, it stops without calling any AI model.
3. It asks the configured agent to write a filing plan: each bookmark into its best existing folder, and one new subfolder only when 2+ new bookmarks share a distinct sub-topic. Anything without a good home stays where it is.
4. The script validates the plan (depth ≤ 2, no deletes, no single-link folders), backs up, applies, checks integrity and logs one line.

Setup, in this order:

1. **Collect** the `places.sqlite` path (from `discover`), the ids of pinned toolbar links to leave alone
   (from `python scripts/weekly_curate.py check --browser firefox --input "<places.sqlite>"`, run while Firefox is closed),
   and the non-interactive command of the agent CLI the user has (you know your own; ask if unsure),
   with a `{prompt}` placeholder and the flag that lets it write files without asking.
2. **Save the config:**
   ```bash
   python scripts/weekly_curate.py setup --input "<places.sqlite>" --pin-id <id> --pin-id <id> --agent-command "<agent-cli> <one-shot flags> {prompt}"
   ```
   It writes `~/.browser-bookmark-curator/config.json`. Backups, logs and run folders live next to it.
3. **Show the job first:**
   ```bash
   python scripts/weekly_curate.py schedule install --dry-run
   ```
   Show the printed entry to the user (`--day` and `--time HH:MM` change the default) and get a yes.
4. **Install:** the same command without `--dry-run`. Confirm with `schedule status`.
5. **Optional test now:** `python scripts/weekly_curate.py run` (needs Firefox closed).

Other commands: `schedule remove` uninstalls the job. `weekly.log` holds one line per run.
Exit codes for `run` and `check`: `0` done or nothing to do, `2` browser open (deferred), `1` error or rejected plan.
