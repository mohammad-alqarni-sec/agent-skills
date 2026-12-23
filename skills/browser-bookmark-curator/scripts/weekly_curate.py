#!/usr/bin/env python3
"""
Weekly bookmark curation for Firefox (stdlib only, Python 3.8+).

  setup     Write the weekly config (bookmark file, pinned links, agent command).
  schedule  Install, inspect or remove the weekly OS job (Fri 16:00 by default).
  run       Entry point for the scheduled job: wait for the browser to close,
            find newly saved loose bookmarks, ask the configured AI agent for a
            filing plan, validate it, then apply it with a backup.
  check     Is the browser closed? Which bookmarks are loose? (exit 2 = open)
  apply     Apply a JSON plan with backup, depth-2 guard and integrity check.

The agent never touches the bookmark database. It only writes plan.json,
which this script validates before applying.
"""

from __future__ import annotations

import argparse
from xml.sax.saxutils import escape as xml_escape
import datetime as dt
import json
import os
import platform
import secrets
import shlex
import shutil
import sqlite3
import string
import subprocess
import sys
import tempfile
import time

BROWSER_PROCESS_NAMES = {
    "firefox": ("firefox.exe", "firefox"),
    "chrome": ("chrome.exe", "chrome", "Google Chrome"),
    "edge": ("msedge.exe", "msedge", "Microsoft Edge"),
    "brave": ("brave.exe", "brave", "Brave Browser"),
    "vivaldi": ("vivaldi.exe", "vivaldi", "Vivaldi"),
}


def is_browser_running(browser: str) -> bool:
    names = BROWSER_PROCESS_NAMES.get(browser.lower(), (browser,))
    system = platform.system()
    if system == "Windows":
        out = subprocess.run(
            ["tasklist", "/NH"],
            capture_output=True,
            text=True,
            check=False,
        ).stdout.lower()
        return any(n.lower() in out for n in names)
    out = subprocess.run(["ps", "-A", "-o", "comm="], capture_output=True, text=True, check=False).stdout.lower()
    return any(n.lower() in out for n in names)


def make_guid() -> str:
    alphabet = string.ascii_letters + string.digits + "-_"
    return "".join(secrets.choice(alphabet) for _ in range(12))


def inspect_firefox_loose(db_path: str, pinned_ids: set[int], scope: tuple = (3, 5)) -> dict:
    """Read-only scratch inspection of folders and loose unorganized bookmarks."""
    with tempfile.TemporaryDirectory(prefix="bmc_weekly_") as tmpdir:
        dst = os.path.join(tmpdir, "places.sqlite")
        shutil.copy2(db_path, dst)
        for ext in ("-wal", "-shm"):
            if os.path.exists(db_path + ext):
                shutil.copy2(db_path + ext, dst + ext)
        conn = sqlite3.connect(dst)
        cur = conn.cursor()
        rows = cur.execute(
            """
            SELECT b.id, b.type, b.parent, b.position, b.title, p.url
            FROM moz_bookmarks b
            LEFT JOIN moz_places p ON b.fk = p.id
            ORDER BY b.parent, b.position
            """
        ).fetchall()
        conn.close()

    folders_by_id = {}
    children_count: dict[int, int] = {}
    for nid, ntype, parent, pos, title, _url in rows:
        if ntype == 2:
            folders_by_id[nid] = {"id": nid, "parent": parent, "position": pos, "title": title or ""}
        if ntype == 1:
            children_count[parent] = children_count.get(parent, 0) + 1

    # Compute folder depth relative to Toolbar (id=3)
    def depth_from_toolbar(fid: int) -> int:
        d = 0
        curr = fid
        seen = set()
        while curr in folders_by_id and curr not in seen and curr not in (0, 1, 2, 3, 4, 5, 6):
            seen.add(curr)
            curr = folders_by_id[curr]["parent"]
            d += 1
        return d

    organized_folders = []
    for fid, info in folders_by_id.items():
        if fid > 6:
            organized_folders.append(
                {
                    "id": fid,
                    "title": info["title"],
                    "parent_id": info["parent"],
                    "parent_title": folders_by_id.get(info["parent"], {}).get("title", ""),
                    "depth": depth_from_toolbar(fid),
                    "link_count": children_count.get(fid, 0),
                }
            )

    # Loose bookmarks = links sitting directly in the Toolbar (3) or Other Bookmarks (5),
    # excluding the pinned daily links.
    loose = []
    for nid, ntype, parent, pos, title, url in rows:
        if ntype == 1 and parent in scope and nid not in pinned_ids:
            loose.append(
                {
                    "id": nid,
                    "parent_id": parent,
                    "title": title or "",
                    "url": url or "",
                }
            )

    return {
        "organized_folders": organized_folders,
        "loose_count": len(loose),
        "loose_bookmarks": loose,
    }


def cmd_check(args: argparse.Namespace) -> int:
    running = is_browser_running(args.browser)
    if running:
        print(
            json.dumps(
                {
                    "status": "deferred",
                    "reason": f"{args.browser} is currently running; deferring safely without reading or modifying live database.",
                },
                indent=2,
            )
        )
        return 2

    pinned = {int(x) for x in args.pin_id} if args.pin_id else set()
    data = inspect_firefox_loose(args.input, pinned)
    data["status"] = "ready" if data["loose_count"] > 0 else "clean"
    print(json.dumps(data, indent=2, ensure_ascii=False))
    return 0


def cmd_apply(args: argparse.Namespace) -> int:
    if is_browser_running(args.browser):
        print(
            json.dumps(
                {
                    "status": "deferred",
                    "reason": f"{args.browser} is currently running; aborting apply safely.",
                },
                indent=2,
            )
        )
        return 2

    with open(args.plan, "r", encoding="utf-8") as fh:
        plan = json.load(fh)
    try:
        result = apply_plan(args.input, plan, args.backup_dir)
    except (RuntimeError, KeyError, ValueError, sqlite3.Error) as exc:
        print(json.dumps({"status": "rejected", "reason": str(exc), "changes": "none (rolled back)"}, indent=2))
        return 1
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def apply_plan(db_path: str, plan: dict, backup_dir: str) -> dict:
    os.makedirs(backup_dir, exist_ok=True)
    ts = time.strftime("%Y%m%d-%H%M%S")
    backup_path = os.path.join(backup_dir, f"places-backup-{ts}.sqlite")
    shutil.copy2(db_path, backup_path)
    for ext in ("-wal", "-shm"):
        if os.path.exists(db_path + ext):
            shutil.copy2(db_path + ext, backup_path + ext)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    now_us = int(time.time() * 1_000_000)

    # Anti-over-categorization guard: strictly enforce max folder depth = 2 under Toolbar (3)
    folders = {
        r[0]: r[1] for r in cur.execute("SELECT id, parent FROM moz_bookmarks WHERE type = 2").fetchall()
    }

    def folder_depth(fid: int) -> int:
        d = 0
        curr = fid
        seen = set()
        while curr in folders and curr not in seen and curr not in (0, 1, 2, 3, 4, 5, 6):
            seen.add(curr)
            curr = folders[curr]
            d += 1
        return d

    created_folders: dict[str, int] = {}
    for sf in plan.get("create_subfolders", []):
        parent_id = int(sf["parent_id"])
        title = sf["title"].strip()
        if folder_depth(parent_id) >= 2:
            raise RuntimeError(
                f"Anti-over-categorization guard: cannot create subfolder '{title}' inside depth-2 folder {parent_id}."
            )
        max_pos = cur.execute(
            "SELECT COALESCE(MAX(position), -1) FROM moz_bookmarks WHERE parent = ?", (parent_id,)
        ).fetchone()[0]
        cur.execute(
            """
            INSERT INTO moz_bookmarks
                (type, fk, parent, position, title, keyword_id, folder_type, dateAdded, lastModified, guid, syncStatus, syncChangeCounter)
            VALUES (2, NULL, ?, ?, ?, NULL, NULL, ?, ?, ?, 0, 1)
            """,
            (parent_id, max_pos + 1, title, now_us, now_us, make_guid()),
        )
        new_id = cur.lastrowid
        folders[new_id] = parent_id
        created_folders[sf["ref"]] = new_id

    moved = 0
    touched_parents: set[int] = set()
    for mv in plan.get("moves", []):
        bid = int(mv["bookmark_id"])
        target_ref = mv["target_folder"]
        target_id = created_folders[target_ref] if isinstance(target_ref, str) and target_ref in created_folders else int(target_ref)
        old_parent = cur.execute("SELECT parent FROM moz_bookmarks WHERE id = ? AND type = 1", (bid,)).fetchone()
        if not old_parent:
            continue
        touched_parents.add(old_parent[0])
        touched_parents.add(target_id)
        max_pos = cur.execute(
            "SELECT COALESCE(MAX(position), -1) FROM moz_bookmarks WHERE parent = ?", (target_id,)
        ).fetchone()[0]
        new_title = mv.get("new_title")
        if new_title:
            cur.execute(
                "UPDATE moz_bookmarks SET parent = ?, position = ?, title = ?, lastModified = ?, syncChangeCounter = syncChangeCounter + 1 WHERE id = ?",
                (target_id, max_pos + 1, new_title, now_us, bid),
            )
        else:
            cur.execute(
                "UPDATE moz_bookmarks SET parent = ?, position = ?, lastModified = ?, syncChangeCounter = syncChangeCounter + 1 WHERE id = ?",
                (target_id, max_pos + 1, now_us, bid),
            )
        moved += 1

    # Re-pack contiguous zero-based positions in every touched parent folder
    for pid in touched_parents:
        children = cur.execute(
            "SELECT id FROM moz_bookmarks WHERE parent = ? ORDER BY position, id", (pid,)
        ).fetchall()
        for idx, (cid,) in enumerate(children):
            cur.execute("UPDATE moz_bookmarks SET position = ? WHERE id = ?", (idx, cid))

    conn.commit()
    cur.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    ic = cur.execute("PRAGMA integrity_check").fetchall()
    fkc = cur.execute("PRAGMA foreign_key_check").fetchall()
    conn.close()

    if ic != [("ok",)] or fkc:
        raise RuntimeError(f"Post-write verification failed: integrity={ic}, fk={fkc}")

    return {
        "status": "applied",
        "backup": backup_path,
        "created_subfolders": created_folders,
        "moved_bookmarks": moved,
        "integrity": "ok",
    }


# ---------------------------------------------------------------------------
# Weekly automation: config, plan validation, scheduled run, OS scheduler
# ---------------------------------------------------------------------------

APP_DIR = os.path.join(os.path.expanduser("~"), ".browser-bookmark-curator")
DEFAULT_CONFIG = os.path.join(APP_DIR, "config.json")
TASK_NAME = "browser-bookmark-curator-weekly"
DAYS = {"MON": 1, "TUE": 2, "WED": 3, "THU": 4, "FRI": 5, "SAT": 6, "SUN": 0}
DAY_NAMES = {"MON": "Monday", "TUE": "Tuesday", "WED": "Wednesday", "THU": "Thursday",
             "FRI": "Friday", "SAT": "Saturday", "SUN": "Sunday"}

# The agent CLI (any vendor) is started inside the run folder in its
# non-interactive mode. It only has to read check.json and write plan.json.
# {prompt} in the configured command is replaced by a one-line instruction.
AGENT_PROMPT = "Read INSTRUCTIONS.md in the current folder and do exactly what it says."

INSTRUCTIONS = """# File newly saved bookmarks

`check.json` (this folder) lists:
- `organized_folders`: existing folders (`id`, `title`, `parent_title`, `depth`, `link_count`).
- `loose_bookmarks`: bookmarks saved since the last tidy-up (`id`, `title`, `url`).

Write `plan.json` in this folder and nothing else. Do not run commands, do not
touch any other file. Format:

```json
{
  "create_subfolders": [{"ref": "new1", "parent_id": 12, "title": "Docs"}],
  "moves": [
    {"bookmark_id": 101, "target_folder": 12, "new_title": "Short clear title"},
    {"bookmark_id": 102, "target_folder": "new1"}
  ]
}
```

Rules:
1. Put each loose bookmark into the existing folder whose topic fits it best.
2. Only if two or more of these new bookmarks share a sub-topic that is clearly
   different from the rest of a top-level folder (depth 1), create one subfolder
   inside that folder. Never more than one new subfolder per folder per run.
   Never create top-level folders. Never go deeper than depth 2.
3. If nothing fits well, leave that bookmark out of `moves`. It stays where it is.
4. `new_title` is optional: a short, clean version of the page title (drop site
   slogans and "| Site name" suffixes). Keep the meaning.
5. Never delete anything.
"""


def load_config(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as fh:
        cfg = json.load(fh)
    cfg.setdefault("browser", "firefox")
    cfg.setdefault("pins", [])
    cfg.setdefault("retry_minutes", 30)
    cfg.setdefault("give_up_at", "23:59")
    cfg.setdefault("agent_timeout_minutes", 20)
    cfg.setdefault("backup_dir", os.path.join(os.path.dirname(os.path.abspath(path)), "backups"))
    cfg.setdefault("runs_dir", os.path.join(os.path.dirname(os.path.abspath(path)), "runs"))
    cfg.setdefault("log", os.path.join(os.path.dirname(os.path.abspath(path)), "weekly.log"))
    cfg.setdefault("state", os.path.join(os.path.dirname(os.path.abspath(path)), "state.json"))
    return cfg


def load_skipped(cfg: dict) -> set:
    """Bookmarks the agent already looked at and chose to leave where they are."""
    try:
        with open(cfg["state"], "r", encoding="utf-8") as fh:
            return set(json.load(fh).get("skipped", []))
    except (OSError, ValueError):
        return set()


def save_skipped(cfg: dict, ids: set) -> None:
    with open(cfg["state"], "w", encoding="utf-8") as fh:
        json.dump({"skipped": sorted(ids)}, fh)


def validate_plan(plan: dict, check: dict) -> list:
    """Return a list of problems; empty means the plan is safe to apply."""
    problems = []
    if not isinstance(plan, dict):
        return ["plan is not a JSON object"]
    folders = {f["id"]: f for f in check["organized_folders"]}
    loose_ids = {b["id"] for b in check["loose_bookmarks"]}
    refs = {}
    per_parent = {}
    for sf in plan.get("create_subfolders", []):
        try:
            ref, parent, title = sf["ref"], int(sf["parent_id"]), str(sf["title"]).strip()
        except (KeyError, TypeError, ValueError):
            problems.append(f"bad subfolder entry: {sf}")
            continue
        if parent not in folders or folders[parent]["depth"] != 1:
            problems.append(f"subfolder '{title}' must go inside an existing top-level folder")
        if not title:
            problems.append("subfolder without a title")
        per_parent[parent] = per_parent.get(parent, 0) + 1
        refs[ref] = 0
    for parent, count in per_parent.items():
        if count > 1:
            problems.append(f"more than one new subfolder inside folder {parent}")
    seen = set()
    for mv in plan.get("moves", []):
        try:
            bid = int(mv["bookmark_id"])
            target = mv["target_folder"]
        except (KeyError, TypeError, ValueError):
            problems.append(f"bad move entry: {mv}")
            continue
        if bid not in loose_ids:
            problems.append(f"bookmark {bid} is not a new loose bookmark")
        if bid in seen:
            problems.append(f"bookmark {bid} moved twice")
        seen.add(bid)
        if isinstance(target, str) and target in refs:
            refs[target] += 1
        else:
            try:
                tid = int(target)
            except (TypeError, ValueError):
                problems.append(f"unknown target folder {target!r}")
                continue
            if tid not in folders:
                problems.append(f"target folder {tid} does not exist")
    for ref, count in refs.items():
        if count < 2:
            problems.append(f"new subfolder '{ref}' would hold {count} bookmark(s); needs 2 or more")
    return problems


def log_line(cfg: dict, message: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(cfg["log"])), exist_ok=True)
    stamp = time.strftime("%Y-%m-%d %H:%M")
    with open(cfg["log"], "a", encoding="utf-8") as fh:
        fh.write(f"{stamp}  {message}\n")


def resolve_agent(argv: list) -> list:
    exe = shutil.which(argv[0])
    if not exe:
        raise FileNotFoundError(f"agent command not found on PATH: {argv[0]}")
    return [exe] + argv[1:]


def cmd_setup(args: argparse.Namespace) -> int:
    if "{prompt}" not in args.agent_command:
        print("--agent-command must contain {prompt}", file=sys.stderr)
        return 1
    agent = shlex.split(args.agent_command, posix=os.name != "nt")
    if os.name == "nt":  # non-POSIX split keeps the quotes; drop them
        agent = [a[1:-1] if len(a) > 1 and a[0] == a[-1] == '"' else a for a in agent]
    cfg = {
        "browser": args.browser,
        "places": os.path.abspath(args.input),
        "pins": [int(x) for x in args.pin_id],
        "agent_command": agent,
        "retry_minutes": 30,
        "give_up_at": "23:59",
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.config)), exist_ok=True)
    with open(args.config, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh, indent=2)
    print(json.dumps({"status": "saved", "config": os.path.abspath(args.config), **cfg}, indent=2))
    return 0


def run_once(cfg: dict) -> dict:
    """One weekly pass. Returns a result dict; never raises for expected situations."""
    stop = dt.datetime.combine(dt.date.today(), dt.time.fromisoformat(cfg["give_up_at"]))
    while is_browser_running(cfg["browser"]):
        wait = dt.timedelta(minutes=cfg["retry_minutes"])
        if dt.datetime.now() + wait > stop:
            return {"status": "deferred", "reason": f"{cfg['browser']} stayed open until {cfg['give_up_at']}"}
        log_line(cfg, f"{cfg['browser']} is open, retrying in {cfg['retry_minutes']} min")
        time.sleep(wait.total_seconds())

    check = inspect_firefox_loose(cfg["places"], set(cfg["pins"]))
    skipped = load_skipped(cfg)
    check["loose_bookmarks"] = [b for b in check["loose_bookmarks"] if b["id"] not in skipped]
    check["loose_count"] = len(check["loose_bookmarks"])
    if check["loose_count"] == 0:
        return {"status": "clean"}

    run_dir = os.path.join(cfg["runs_dir"], time.strftime("%Y%m%d-%H%M%S"))
    os.makedirs(run_dir, exist_ok=True)
    with open(os.path.join(run_dir, "check.json"), "w", encoding="utf-8") as fh:
        json.dump(check, fh, indent=2, ensure_ascii=False)
    with open(os.path.join(run_dir, "INSTRUCTIONS.md"), "w", encoding="utf-8") as fh:
        fh.write(INSTRUCTIONS)

    argv = [AGENT_PROMPT if a == "{prompt}" else a for a in cfg["agent_command"]]
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        proc = subprocess.run(resolve_agent(argv), cwd=run_dir, capture_output=True, text=True,
                              encoding="utf-8", errors="replace",
                              timeout=cfg["agent_timeout_minutes"] * 60, creationflags=flags)
        with open(os.path.join(run_dir, "agent.log"), "w", encoding="utf-8") as fh:
            fh.write(proc.stdout or "")
            fh.write(proc.stderr or "")
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"status": "error", "reason": f"agent failed: {exc}", "run_dir": run_dir}

    plan_path = os.path.join(run_dir, "plan.json")
    if not os.path.exists(plan_path):
        return {"status": "error", "reason": "agent wrote no plan.json", "run_dir": run_dir}
    with open(plan_path, "r", encoding="utf-8") as fh:
        plan = json.load(fh)
    problems = validate_plan(plan, check)
    if problems:
        return {"status": "rejected", "problems": problems, "run_dir": run_dir}
    loose_ids = {b["id"] for b in check["loose_bookmarks"]}
    left_ids = loose_ids - {int(mv["bookmark_id"]) for mv in plan.get("moves", [])}
    if not plan.get("moves"):
        save_skipped(cfg, skipped | left_ids)
        return {"status": "clean", "note": "agent found no good home for the new bookmarks", "run_dir": run_dir}

    # The browser may have been opened while the agent was thinking.
    if is_browser_running(cfg["browser"]):
        return {"status": "deferred", "reason": "browser opened before apply", "run_dir": run_dir}
    result = apply_plan(cfg["places"], plan, cfg["backup_dir"])
    save_skipped(cfg, skipped | left_ids)  # don't ask the agent about these again
    result.update({"run_dir": run_dir, "left_in_place": len(left_ids)})
    return result


def cmd_run(args: argparse.Namespace) -> int:
    cfg = load_config(args.config)
    try:
        result = run_once(cfg)
    except Exception as exc:  # keep the scheduler log useful
        result = {"status": "error", "reason": repr(exc)}
    summary = result["status"]
    if result["status"] == "applied":
        summary += f": filed {result['moved_bookmarks']}, new subfolders {len(result['created_subfolders'])}, " \
                   f"left {result['left_in_place']}, backup {os.path.basename(result['backup'])}"
    elif "reason" in result:
        summary += f": {result['reason']}"
    elif "problems" in result:
        summary += f": {'; '.join(result['problems'])}"
    log_line(cfg, summary)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return {"applied": 0, "clean": 0, "deferred": 2}.get(result["status"], 1)


def _python_for_scheduler() -> str:
    exe = sys.executable
    if os.name == "nt":
        w = os.path.join(os.path.dirname(exe), "pythonw.exe")
        if os.path.exists(w):
            return w
    return exe


def _windows_task_xml(cmd: str, arguments: str, day: str, hh: int, mm: int) -> str:
    return f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>Weekly bookmark tidy-up (browser-bookmark-curator)</Description></RegistrationInfo>
  <Triggers>
    <CalendarTrigger>
      <StartBoundary>2026-01-02T{hh:02d}:{mm:02d}:00</StartBoundary>
      <ScheduleByWeek><DaysOfWeek><{DAY_NAMES[day]} /></DaysOfWeek><WeeksInterval>1</WeeksInterval></ScheduleByWeek>
    </CalendarTrigger>
  </Triggers>
  <Settings>
    <StartWhenAvailable>true</StartWhenAvailable>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <ExecutionTimeLimit>PT12H</ExecutionTimeLimit>
  </Settings>
  <Actions><Exec><Command>{xml_escape(cmd)}</Command><Arguments>{xml_escape(arguments)}</Arguments></Exec></Actions>
</Task>
"""


def cmd_schedule(args: argparse.Namespace) -> int:
    system = platform.system()
    script = os.path.abspath(__file__)
    config = os.path.abspath(args.config)
    hh, mm = (int(x) for x in args.time.split(":"))
    day = args.day.upper()
    py = _python_for_scheduler()
    run_args = f'"{script}" run --config "{config}"'

    if system == "Windows":
        xml = _windows_task_xml(py, run_args.replace("&", "&amp;"), day, hh, mm)
        if args.action == "install":
            if args.dry_run:
                print(xml)
                return 0
            with tempfile.NamedTemporaryFile("w", suffix=".xml", delete=False, encoding="utf-16") as fh:
                fh.write(xml)
            try:
                r = subprocess.run(["schtasks", "/Create", "/TN", TASK_NAME, "/XML", fh.name, "/F"],
                                   capture_output=True, text=True)
            finally:
                os.unlink(fh.name)
        elif args.action == "status":
            r = subprocess.run(["schtasks", "/Query", "/TN", TASK_NAME, "/FO", "LIST"], capture_output=True, text=True)
        else:
            r = subprocess.run(["schtasks", "/Delete", "/TN", TASK_NAME, "/F"], capture_output=True, text=True)
        print((r.stdout or "") + (r.stderr or ""))
        return r.returncode

    if system == "Darwin":
        plist = os.path.expanduser(f"~/Library/LaunchAgents/com.{TASK_NAME}.plist")
        body = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.{TASK_NAME}</string>
  <key>ProgramArguments</key><array>
    <string>{py}</string><string>{script}</string><string>run</string><string>--config</string><string>{config}</string>
  </array>
  <key>StartCalendarInterval</key><dict>
    <key>Weekday</key><integer>{DAYS[day]}</integer><key>Hour</key><integer>{hh}</integer><key>Minute</key><integer>{mm}</integer>
  </dict>
</dict></plist>
"""
        if args.action == "install":
            if args.dry_run:
                print(f"# {plist}\n{body}")
                return 0
            os.makedirs(os.path.dirname(plist), exist_ok=True)
            subprocess.run(["launchctl", "unload", plist], capture_output=True)
            with open(plist, "w", encoding="utf-8") as fh:
                fh.write(body)
            r = subprocess.run(["launchctl", "load", "-w", plist], capture_output=True, text=True)
        elif args.action == "status":
            r = subprocess.run(["launchctl", "list", f"com.{TASK_NAME}"], capture_output=True, text=True)
        else:
            r = subprocess.run(["launchctl", "unload", "-w", plist], capture_output=True, text=True)
            if os.path.exists(plist):
                os.unlink(plist)
        print((r.stdout or "") + (r.stderr or ""))
        return r.returncode

    # Linux and other Unix: user crontab, one tagged line
    line = f'{mm} {hh} * * {DAYS[day]} "{py}" {run_args} >/dev/null 2>&1  # {TASK_NAME}'
    current = subprocess.run(["crontab", "-l"], capture_output=True, text=True).stdout
    kept = [ln for ln in current.splitlines() if TASK_NAME not in ln]
    if args.action == "status":
        print("\n".join(ln for ln in current.splitlines() if TASK_NAME in ln) or "not installed")
        return 0
    if args.action == "install":
        if args.dry_run:
            print(line)
            return 0
        kept.append(line)
    r = subprocess.run(["crontab", "-"], input="\n".join(kept) + "\n", capture_output=True, text=True)
    print((r.stdout or "") + (r.stderr or "") or "ok")
    return r.returncode


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Safe weekly browser bookmark auto-curate helper.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_chk = sub.add_parser("check", help="Check if browser is closed and list loose unorganized bookmarks.")
    p_chk.add_argument("--browser", default="firefox", help="Target browser process group (default: firefox).")
    p_chk.add_argument("--input", required=True, help="Path to places.sqlite.")
    p_chk.add_argument("--pin-id", action="append", default=[], help="Bookmark ID to keep pinned on toolbar.")

    p_app = sub.add_parser("apply", help="Apply a JSON curation plan safely with backup and depth guard.")
    p_app.add_argument("--browser", default="firefox", help="Target browser process group (default: firefox).")
    p_app.add_argument("--input", required=True, help="Path to places.sqlite.")
    p_app.add_argument("--plan", required=True, help="Path to JSON move/subfolder plan.")
    p_app.add_argument("--backup-dir", required=True, help="Directory for timestamped backups.")

    p_set = sub.add_parser("setup", help="Write the weekly automation config.")
    p_set.add_argument("--input", required=True, help="Path to places.sqlite.")
    p_set.add_argument("--browser", default="firefox")
    p_set.add_argument("--pin-id", action="append", default=[], help="Pinned toolbar link to leave alone.")
    p_set.add_argument("--agent-command", required=True,
                       help="Your agent CLI in non-interactive mode, with a {prompt} placeholder, "
                            "e.g. 'my-agent --print {prompt}'. It must be allowed to write plan.json.")
    p_set.add_argument("--config", default=DEFAULT_CONFIG)

    p_run = sub.add_parser("run", help="Scheduled entry point: one weekly pass.")
    p_run.add_argument("--config", default=DEFAULT_CONFIG)

    p_sch = sub.add_parser("schedule", help="Install, show or remove the weekly OS job.")
    p_sch.add_argument("action", choices=["install", "status", "remove"])
    p_sch.add_argument("--config", default=DEFAULT_CONFIG)
    p_sch.add_argument("--day", default="FRI", choices=sorted(DAYS))
    p_sch.add_argument("--time", default="16:00", help="24h local time, HH:MM.")
    p_sch.add_argument("--dry-run", action="store_true", help="Print the job instead of installing it.")

    args = parser.parse_args()
    handlers = {"check": cmd_check, "apply": cmd_apply, "setup": cmd_setup, "run": cmd_run, "schedule": cmd_schedule}
    return handlers[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
