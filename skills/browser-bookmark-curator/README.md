# Browser Bookmark Curator

An [Agent Skill](https://agentskills.io) that turns a cluttered bookmarks bar into a few clean folders, without losing a link, and can keep it tidy every week.

Works with any agent that supports Agent Skills. Firefox, Chrome, Edge, Brave and Vivaldi on Windows, macOS and Linux. The scripts need only Python 3.8+.

<img src="../../.github/images/lang-en-on.svg" height="34" alt="English (current)"><a href="README.ar.md"><img src="../../.github/images/lang-ar-off.svg" height="34" alt="العربية"></a>

![Firefox bookmarks toolbar before and after](../../.github/images/browser-bookmark-curator/before-after.png)

<sub>Demo profile with public sites, no personal data.</sub>

## Install

```bash
npx skills add mohammad-alqarni-sec/agent-skills --skill browser-bookmark-curator
```

Or clone the repository and copy `skills/browser-bookmark-curator` into your agent's skills folder, for example `~/.agents/skills/browser-bookmark-curator`:

```bash
git clone https://github.com/mohammad-alqarni-sec/agent-skills
```

## Use

Ask your agent to *"organize my bookmarks"*. It starts with one question: **once now, or weekly?**

**Once now.** The agent reads a copy of your bookmarks, finds duplicates, tracking parameters and dead weight, and proposes a layout: 1–3 pinned links and 5–8 folders. Nothing changes until you approve. Then it asks you to close the browser and applies the change.

**Weekly** (Firefox). A scheduled job runs every Friday at 16:00 (configurable) and:

1. Waits if Firefox is open, retrying every 30 minutes until midnight. It never closes it.
2. Finds bookmarks you saved loose on the toolbar since last time. If there are none, it stops without calling an AI model.
3. Asks your agent's command-line tool, whichever model you use, to file each one into its existing folder, adding a subfolder only when two or more new links share a distinct topic.
4. Validates the plan, backs up, applies and logs one line.

It uses Task Scheduler on Windows, launchd on macOS and cron on Linux, and shows you the exact entry before installing it.

## Safety

- Reads from a copy, and writes only while the browser is closed.
- Timestamped backup before every write, one atomic transaction, integrity check after.
- At most two folder levels, and no single-link folders.
- The weekly job never deletes anything. The AI only writes a plan, which the script checks before applying.
- Never touches passwords, cookies or logins.

## How it works

![The six steps, from the messy toolbar to the verified result](../../.github/images/browser-bookmark-curator/process.png)

<sub>Terminal panels show real output from the bundled scripts.</sub>

| File | Purpose |
|---|---|
| [`SKILL.md`](SKILL.md) | Instructions the agent follows |
| [`scripts/inspect_bookmarks.py`](scripts/inspect_bookmarks.py) | `discover`, `inspect`, `diff`, `verify` |
| [`scripts/weekly_curate.py`](scripts/weekly_curate.py) | `setup`, `schedule`, `run`, `check`, `apply` |
| [`references/browser-schemas.md`](references/browser-schemas.md) | Profile paths, database rules, weekly job details |

## License

[MIT](LICENSE)
