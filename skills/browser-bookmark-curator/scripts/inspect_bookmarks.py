#!/usr/bin/env python3
"""
Zero-dependency bookmark discovery, read-only inspection, delta comparison,
and integrity verification helper for Firefox (places.sqlite) and Chromium
(Bookmarks JSON) profiles.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import platform
import shutil
import sqlite3
import sys
import tempfile
from collections import Counter
from urllib.parse import parse_qsl, urlparse

TRACKING_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "gclid",
    "gclsrc",
    "gad_source",
    "gad_campaignid",
    "fbclid",
    "mc_cid",
    "mc_eid",
    "ref_src",
}


def discover_stores() -> list[dict]:
    """Locate Firefox and Chromium bookmark stores on the current OS."""
    system = platform.system()
    home = os.path.expanduser("~")
    found: list[dict] = []

    ff_globs: list[str] = []
    chromium_bases: list[tuple[str, str]] = []

    if system == "Windows":
        appdata = os.environ.get("APPDATA", "")
        local = os.environ.get("LOCALAPPDATA", "")
        if appdata:
            ff_globs.append(os.path.join(appdata, "Mozilla", "Firefox", "Profiles", "*", "places.sqlite"))
        if local:
            ff_globs.append(
                os.path.join(
                    local,
                    "Packages",
                    "Mozilla.Firefox_*",
                    "LocalCache",
                    "Roaming",
                    "Mozilla",
                    "Firefox",
                    "Profiles",
                    "*",
                    "places.sqlite",
                )
            )
            chromium_bases.extend(
                [
                    ("chrome", os.path.join(local, "Google", "Chrome", "User Data")),
                    ("edge", os.path.join(local, "Microsoft", "Edge", "User Data")),
                    ("brave", os.path.join(local, "BraveSoftware", "Brave-Browser", "User Data")),
                    ("vivaldi", os.path.join(local, "Vivaldi", "User Data")),
                ]
            )
    elif system == "Darwin":
        app_sup = os.path.join(home, "Library", "Application Support")
        ff_globs.append(os.path.join(app_sup, "Firefox", "Profiles", "*", "places.sqlite"))
        chromium_bases.extend(
            [
                ("chrome", os.path.join(app_sup, "Google", "Chrome")),
                ("edge", os.path.join(app_sup, "Microsoft Edge")),
                ("brave", os.path.join(app_sup, "BraveSoftware", "Brave-Browser")),
                ("vivaldi", os.path.join(app_sup, "Vivaldi")),
            ]
        )
    else:
        ff_globs.extend(
            [
                os.path.join(home, ".mozilla", "firefox", "*", "places.sqlite"),
                os.path.join(home, "snap", "firefox", "common", ".mozilla", "firefox", "*", "places.sqlite"),
                os.path.join(home, ".var", "app", "org.mozilla.firefox", ".mozilla", "firefox", "*", "places.sqlite"),
            ]
        )
        cfg = os.path.join(home, ".config")
        chromium_bases.extend(
            [
                ("chrome", os.path.join(cfg, "google-chrome")),
                ("edge", os.path.join(cfg, "microsoft-edge")),
                ("brave", os.path.join(cfg, "BraveSoftware", "Brave-Browser")),
                ("vivaldi", os.path.join(cfg, "vivaldi")),
            ]
        )

    for pattern in ff_globs:
        for path in sorted(glob.glob(pattern)):
            profile_dir = os.path.dirname(path)
            found.append(
                {
                    "browser": "firefox",
                    "engine": "sqlite",
                    "profile": os.path.basename(profile_dir),
                    "path": path,
                    "sync_detected": os.path.exists(os.path.join(profile_dir, "signedInUser.json")),
                }
            )

    for browser, base in chromium_bases:
        if not os.path.isdir(base):
            continue
        for path in sorted(glob.glob(os.path.join(base, "*", "Bookmarks"))):
            profile_dir = os.path.dirname(path)
            found.append(
                {
                    "browser": browser,
                    "engine": "chromium-json",
                    "profile": os.path.basename(profile_dir),
                    "path": path,
                    "sync_detected": None,
                }
            )

    return found


def detect_engine(path: str) -> str:
    with open(path, "rb") as fh:
        header = fh.read(16)
    if header.startswith(b"SQLite format 3"):
        return "sqlite"
    return "chromium-json"


def load_firefox_items(path: str) -> tuple[list[dict], list[dict]]:
    """Copy places.sqlite (+wal/shm) to a temp dir and read bookmarks safely."""
    with tempfile.TemporaryDirectory(prefix="bmc_ro_") as tmpdir:
        dst = os.path.join(tmpdir, "places.sqlite")
        shutil.copy2(path, dst)
        for ext in ("-wal", "-shm"):
            if os.path.exists(path + ext):
                shutil.copy2(path + ext, dst + ext)
        conn = sqlite3.connect(dst)
        cur = conn.cursor()
        rows = cur.execute(
            """
            SELECT b.id, b.type, b.parent, b.position, b.title, p.url, b.guid
            FROM moz_bookmarks b
            LEFT JOIN moz_places p ON b.fk = p.id
            ORDER BY b.parent, b.position
            """
        ).fetchall()
        conn.close()

    folders: list[dict] = []
    links: list[dict] = []
    for nid, ntype, parent, pos, title, url, guid in rows:
        if ntype == 2:
            folders.append(
                {"id": str(nid), "parent": str(parent), "position": pos, "title": title or "", "guid": guid}
            )
        elif ntype == 1:
            links.append(
                {
                    "id": str(nid),
                    "parent": str(parent),
                    "position": pos,
                    "title": title or "",
                    "url": url or "",
                    "guid": guid,
                }
            )
    return folders, links


def load_chromium_items(path: str) -> tuple[list[dict], list[dict]]:
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    folders: list[dict] = []
    links: list[dict] = []

    def walk(node: dict, parent_id: str, pos: int) -> None:
        ntype = node.get("type")
        nid = str(node.get("id", ""))
        guid = node.get("guid", "")
        name = node.get("name", "")
        if ntype == "folder":
            folders.append({"id": nid, "parent": parent_id, "position": pos, "title": name, "guid": guid})
            for idx, child in enumerate(node.get("children", [])):
                walk(child, nid, idx)
        elif ntype == "url":
            links.append(
                {
                    "id": nid,
                    "parent": parent_id,
                    "position": pos,
                    "title": name,
                    "url": node.get("url", ""),
                    "guid": guid,
                }
            )

    roots = data.get("roots", {})
    for idx, (_key, root_node) in enumerate(roots.items()):
        if isinstance(root_node, dict):
            walk(root_node, "0", idx)
    return folders, links


def load_items(path: str) -> tuple[str, list[dict], list[dict]]:
    engine = detect_engine(path)
    if engine == "sqlite":
        folders, links = load_firefox_items(path)
    else:
        folders, links = load_chromium_items(path)
    return engine, folders, links


def has_tracking_params(url: str) -> list[str]:
    parsed = urlparse(url)
    return sorted({k for k, _ in parse_qsl(parsed.query, keep_blank_values=True) if k.lower() in TRACKING_PARAMS})


def cmd_discover(_args: argparse.Namespace) -> int:
    stores = discover_stores()
    print(json.dumps({"stores": stores}, indent=2, ensure_ascii=False))
    return 0


def cmd_inspect(args: argparse.Namespace) -> int:
    engine, folders, links = load_items(args.input)
    url_counts = Counter(item["url"] for item in links if item["url"])
    duplicates = [{"url": u, "count": c} for u, c in url_counts.items() if c > 1]
    tracking = [
        {"id": item["id"], "title": item["title"], "url": item["url"], "params": params}
        for item in links
        if (params := has_tracking_params(item["url"]))
    ]
    report = {
        "engine": engine,
        "total_folders": len(folders),
        "total_links": len(links),
        "duplicate_urls": duplicates,
        "tracking_param_links": tracking,
        "folders": folders,
        "links": links,
    }
    output = json.dumps(report, indent=2, ensure_ascii=False)
    if args.snapshot:
        with open(args.snapshot, "w", encoding="utf-8") as fh:
            fh.write(output)
    print(output)
    return 0


def cmd_diff(args: argparse.Namespace) -> int:
    with open(args.old, "r", encoding="utf-8") as fh:
        old_data = json.load(fh)
    old_links = {item["id"]: item for item in old_data.get("links", [])}
    _engine, _folders, new_list = load_items(args.new)
    new_links = {item["id"]: item for item in new_list}

    added = [new_links[i] for i in sorted(set(new_links) - set(old_links), key=str)]
    removed = [old_links[i] for i in sorted(set(old_links) - set(new_links), key=str)]
    result = {
        "old_count": len(old_links),
        "new_count": len(new_links),
        "added_count": len(added),
        "removed_count": len(removed),
        "added": added,
        "removed": removed,
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    engine = detect_engine(args.input)
    errors: list[str] = []
    stats: dict = {"engine": engine}

    if engine == "sqlite":
        with tempfile.TemporaryDirectory(prefix="bmc_verify_") as tmpdir:
            dst = os.path.join(tmpdir, "places.sqlite")
            shutil.copy2(args.input, dst)
            for ext in ("-wal", "-shm"):
                if os.path.exists(args.input + ext):
                    shutil.copy2(args.input + ext, dst + ext)
            conn = sqlite3.connect(dst)
            cur = conn.cursor()

            ic = cur.execute("PRAGMA integrity_check").fetchall()
            if ic != [("ok",)]:
                errors.append(f"integrity_check failed: {ic}")

            fkc = cur.execute("PRAGMA foreign_key_check").fetchall()
            if fkc:
                errors.append(f"foreign_key_check failed: {len(fkc)} violation(s)")

            orphans = cur.execute(
                "SELECT id FROM moz_bookmarks WHERE parent != 0 AND parent NOT IN (SELECT id FROM moz_bookmarks WHERE type = 2)"
            ).fetchall()
            if orphans:
                errors.append(f"orphan bookmarks found: {[r[0] for r in orphans]}")

            null_urls = cur.execute(
                "SELECT b.id FROM moz_bookmarks b LEFT JOIN moz_places p ON b.fk = p.id WHERE b.type = 1 AND p.url IS NULL"
            ).fetchall()
            if null_urls:
                errors.append(f"bookmark links with NULL URL: {[r[0] for r in null_urls]}")

            dup_pos = cur.execute(
                "SELECT parent, position, COUNT(*) FROM moz_bookmarks GROUP BY parent, position HAVING COUNT(*) > 1"
            ).fetchall()
            if dup_pos:
                errors.append(f"duplicate (parent, position) slots: {dup_pos}")

            bad_guids = cur.execute(
                "SELECT id FROM moz_bookmarks WHERE guid IS NULL OR length(guid) != 12"
            ).fetchall()
            if bad_guids:
                errors.append(f"invalid GUIDs found: {[r[0] for r in bad_guids]}")

            stats["total_links"] = cur.execute("SELECT COUNT(*) FROM moz_bookmarks WHERE type = 1").fetchone()[0]
            stats["total_folders"] = cur.execute("SELECT COUNT(*) FROM moz_bookmarks WHERE type = 2").fetchone()[0]
            conn.close()
    else:
        try:
            folders, links = load_chromium_items(args.input)
            all_ids = [x["id"] for x in folders + links]
            all_guids = [x["guid"] for x in folders + links if x["guid"]]
            dup_ids = [i for i, c in Counter(all_ids).items() if c > 1]
            dup_guids = [g for g, c in Counter(all_guids).items() if c > 1]
            if dup_ids:
                errors.append(f"duplicate node IDs: {dup_ids}")
            if dup_guids:
                errors.append(f"duplicate node GUIDs: {dup_guids}")
            empty_urls = [x["id"] for x in links if not x["url"]]
            if empty_urls:
                errors.append(f"bookmark links with empty URL: {empty_urls}")
            stats["total_links"] = len(links)
            stats["total_folders"] = len(folders)
        except Exception as exc:
            errors.append(f"JSON parse error: {exc}")

    if args.expected_links is not None and stats.get("total_links") != args.expected_links:
        errors.append(f"expected {args.expected_links} links, found {stats.get('total_links')}")

    result = {"ok": len(errors) == 0, "stats": stats, "errors": errors}
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if not errors else 1


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Safe browser bookmark inspection and verification utility.")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("discover", help="Discover local Firefox and Chromium bookmark stores.")

    p_ins = sub.add_parser("inspect", help="Read-only inventory, duplicate scan, and tracking-param audit.")
    p_ins.add_argument("--input", required=True, help="Path to places.sqlite or Chromium Bookmarks JSON.")
    p_ins.add_argument("--snapshot", help="Optional path to save JSON snapshot for later delta diff.")

    p_diff = sub.add_parser("diff", help="Compare an earlier JSON snapshot against the current bookmark store.")
    p_diff.add_argument("--old", required=True, help="Path to earlier snapshot JSON.")
    p_diff.add_argument("--new", required=True, help="Path to current places.sqlite or Bookmarks JSON.")

    p_ver = sub.add_parser("verify", help="Verify SQLite or JSON bookmark integrity (read-only).")
    p_ver.add_argument("--input", required=True, help="Path to places.sqlite or Chromium Bookmarks JSON.")
    p_ver.add_argument("--expected-links", type=int, help="Optional expected total bookmark link count.")

    args = parser.parse_args()
    if args.command == "discover":
        return cmd_discover(args)
    if args.command == "inspect":
        return cmd_inspect(args)
    if args.command == "diff":
        return cmd_diff(args)
    if args.command == "verify":
        return cmd_verify(args)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
