# Browser Bookmark Schemas, Profile Paths & Weekly Scheduling

Technical reference for safely inspecting, reorganizing, and scheduling weekly maintenance of bookmarks across Firefox and Chromium-based browsers on Windows, macOS, and Linux.

---

## 1. Profile Locations by Operating System

### Firefox (`places.sqlite`)
Inspect `profiles.ini` first to identify the active release profile (typically `*.default-release`), checking both standard and packaged installs:

| OS | Install Variant | Base Path |
| :--- | :--- | :--- |
| Windows | Standard Installer | `%APPDATA%\Mozilla\Firefox\Profiles\<profile>\places.sqlite` |
| Windows | Microsoft Store (MSIX) | `%LOCALAPPDATA%\Packages\Mozilla.Firefox_*\LocalCache\Roaming\Mozilla\Firefox\Profiles\<profile>\places.sqlite` |
| macOS | Standard | `~/Library/Application Support/Firefox/Profiles/<profile>/places.sqlite` |
| Linux | Standard | `~/.mozilla/firefox/<profile>/places.sqlite` |
| Linux | Snap / Flatpak | `~/snap/firefox/common/.mozilla/firefox/` or `~/.var/app/org.mozilla.firefox/.mozilla/firefox/` |

### Chromium Browsers (`Bookmarks` JSON)

| Browser | Windows | macOS | Linux |
| :--- | :--- | :--- | :--- |
| Google Chrome | `%LOCALAPPDATA%\Google\Chrome\User Data\<Profile>\Bookmarks` | `~/Library/Application Support/Google/Chrome/<Profile>/Bookmarks` | `~/.config/google-chrome/<Profile>/Bookmarks` |
| Microsoft Edge | `%LOCALAPPDATA%\Microsoft\Edge\User Data\<Profile>\Bookmarks` | `~/Library/Application Support/Microsoft Edge/<Profile>/Bookmarks` | `~/.config/microsoft-edge/<Profile>/Bookmarks` |
| Brave | `%LOCALAPPDATA%\BraveSoftware\Brave-Browser\User Data\<Profile>\Bookmarks` | `~/Library/Application Support/BraveSoftware/Brave-Browser/<Profile>/Bookmarks` | `~/.config/BraveSoftware/Brave-Browser/<Profile>/Bookmarks` |
| Vivaldi | `%LOCALAPPDATA%\Vivaldi\User Data\<Profile>\Bookmarks` | `~/Library/Application Support/Vivaldi/<Profile>/Bookmarks` | `~/.config/vivaldi/<Profile>/Bookmarks` |

---

## 2. Firefox `places.sqlite` Mutation Invariants

- Built-in root folder IDs (never delete or alter `guid`):
  `1` (`root________`), `2` (`menu________`), `3` (`toolbar_____`), `4` (`tags________`), `5` (`unfiled_____`), `6` (`mobile______`).
- **Browser Must Be Closed:** Never write while `firefox` / `firefox.exe` is running.
- **Preserve Identity on Move/Rename:** Update `parent`, `position`, `title`, `lastModified`, and `syncChangeCounter` in-place so `id`, `guid`, and `dateAdded` remain intact.
- **Maintain `moz_places.foreign_count`:** Decrement on bookmark deletion; decrement old `fk` and increment new `fk` when repointing a URL (reusing an existing clean `moz_places.id` whenever available).
- **GUIDs & Positions:** New folders require a unique 12-character URL-safe GUID (`[A-Za-z0-9_-]{12}`); every parent folder must have contiguous zero-based `position` values (`0, 1, 2, ...`).
- **Flush & Verify:** Commit atomically, run `PRAGMA wal_checkpoint(TRUNCATE)`, and confirm `PRAGMA integrity_check == ok`, `PRAGMA foreign_key_check == []`, `0` orphans, `0` null URLs, and `0` duplicate positions.

---

## 3. Chromium `Bookmarks` JSON Invariants

- Top-level keys: `checksum`, `roots` (`bookmark_bar`, `other`, `synced`), `version` (`1`).
- Keep numeric string `id` and UUIDv4 `guid` unique across every node.
- Write UTF-8 JSON to a temp file and atomically replace `Bookmarks` only while the browser is closed.

---

## 4. Weekly Automation (`scripts/weekly_curate.py`, Firefox)

### How a scheduled run works
1. The OS scheduler starts `weekly_curate.py run --config <config.json>` (Friday 16:00 by default).
2. If the browser is open, the script waits and retries every 30 minutes until 23:59, then gives up
   for the week (`deferred`). It never closes the browser.
3. It copies `places.sqlite` to a temp folder and lists **loose bookmarks**: links sitting directly on
   the Bookmarks Toolbar or in Other Bookmarks, minus the pinned ids. None → `clean`, no AI call.
4. It creates `runs/<timestamp>/` with `check.json` and `INSTRUCTIONS.md`, then starts the configured
   agent CLI inside that folder. The agent's only job is to write `plan.json`.
5. The script validates the plan (see below). If valid and the browser is still closed, it backs up,
   applies in one transaction, checkpoints the WAL and runs `integrity_check` + `foreign_key_check`.
6. Bookmarks the agent left in place are remembered in `state.json` and not sent again.
7. One line is appended to `weekly.log`. Exit codes: `0` applied/clean, `2` deferred, `1` error/rejected.

### Agent command (`setup --agent-command`)
Any agent CLI works. Give its non-interactive (one-shot) form with a `{prompt}` placeholder, plus
whatever flag lets it write files in the current folder without asking, for example
`my-agent --print "{prompt}" --allow-write`. The script fills `{prompt}` with:
*"Read INSTRUCTIONS.md in the current folder and do exactly what it says."*

### Plan format

```json
{
  "create_subfolders": [{ "ref": "new1", "parent_id": 19, "title": "Hosting" }],
  "moves": [
    { "bookmark_id": 66, "target_folder": "new1", "new_title": "Supabase" },
    { "bookmark_id": 69, "target_folder": 9 }
  ]
}
```

### Validation rules (a plan breaking any of them is rejected, nothing is written)
- New subfolders only inside an existing **depth-1** folder, at most one per folder per run.
- Every new subfolder must receive **2 or more** bookmarks.
- Only loose bookmarks may move, each once, into an existing or newly created folder.
- No deletes. `apply_plan` re-checks depth inside the transaction, so depth 3 is impossible.

### Scheduler entries (`schedule install|status|remove`, `--dry-run` prints without installing)
- **Windows:** Task Scheduler task `browser-bookmark-curator-weekly`, weekly trigger,
  `StartWhenAvailable` (runs after a missed start), runs as the signed-in user via `pythonw.exe`.
- **macOS:** `~/Library/LaunchAgents/com.browser-bookmark-curator-weekly.plist` (`StartCalendarInterval`).
- **Linux:** one crontab line tagged `# browser-bookmark-curator-weekly`, e.g. `0 16 * * 5`.
