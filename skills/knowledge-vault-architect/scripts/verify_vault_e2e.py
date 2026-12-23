"""Deterministic End-to-End Obsidian Vault Health & Anti-Hairball Auditor.

Usage:
    python verify_vault_e2e.py --vault "<path/to/vault>"
"""
import argparse
import json
import os
import re
import sys


def strip_code(md: str) -> str:
    md = re.sub(r"```.*?```", "", md, flags=re.S)
    md = re.sub(r"`[^`\n]+`", "", md)
    return md


def audit_vault(vault: str) -> int:
    vault = os.path.abspath(vault)
    errors = []
    warnings = []

    all_files = {}        # rel_posix -> full_path
    by_basename_ext = {}  # filename_with_ext.lower() -> [rel_posix]
    by_stem = {}          # stem_without_ext.lower() -> [rel_posix]

    for root, dirs, files in os.walk(vault):
        dirs[:] = [d for d in dirs if d != ".obsidian"]
        for d in dirs:
            if d.startswith(".") or d == "__pycache__":
                errors.append(
                    f"Leftover hidden/temp directory in vault: "
                    f"{os.path.relpath(os.path.join(root, d), vault)}"
                )
        for f in files:
            full = os.path.join(root, f)
            rel = os.path.relpath(full, vault).replace("\\", "/")
            all_files[rel] = full
            by_basename_ext.setdefault(f.lower(), []).append(rel)
            if f.lower().endswith(".md"):
                by_stem.setdefault(f[:-3].lower(), []).append(rel)
            elif f.lower().endswith((".base", ".canvas")):
                by_stem.setdefault(os.path.splitext(f)[0].lower(), []).append(rel)

    print(f"Vault: {vault}")
    print(f"Total vault files (excluding .obsidian): {len(all_files)}")

    # 1. Check zero loose files at vault root & zero homeless notes in numbered domain roots
    for rel in sorted(all_files):
        parts = rel.split("/")
        if len(parts) == 1:
            errors.append(f"Loose file at vault root: {rel}")
        elif len(parts) == 2:
            top, fname = parts[0], parts[1]
            if top.startswith("00"):
                if not fname.endswith((".canvas", "MOC.md")) and fname not in ("Dashboard.md", "Home.md"):
                    warnings.append(f"Check root hub file in 00: {rel}")
            else:
                if not fname.endswith("MOC.md"):
                    errors.append(f"Homeless note/file not inside a nested subfolder: {rel}")

    def resolve_target(target_raw: str):
        t = target_raw.strip()
        if r"\|" in t:
            t = t.split(r"\|", 1)[0]
        elif "|" in t:
            t = t.split("|", 1)[0]
        for ch in ("#", "^"):
            if ch in t:
                t = t[:t.index(ch)]
        t = t.strip()
        if not t:
            return "SELF"
        t_norm = t.replace("\\", "/")
        if t_norm in all_files:
            return t_norm
        if (t_norm + ".md") in all_files:
            return t_norm + ".md"
        low = os.path.basename(t_norm).lower()
        if low in by_basename_ext:
            return by_basename_ext[low][0]
        if low in by_stem:
            return by_stem[low][0]
        return None

    inbound = {rel: set() for rel in all_files if rel.endswith(".md")}
    outbound = {rel: set() for rel in all_files if rel.endswith(".md")}
    cert_tagged = 0
    dashboard_backlinks = []

    # 2. Audit every Markdown file
    for rel, full in sorted(all_files.items()):
        if not rel.endswith(".md"):
            continue
        txt = open(full, "r", encoding="utf-8", errors="replace").read()
        if len(txt.strip()) < 50:
            errors.append(f"Empty or stub note (<50 chars): {rel}")
        if not (txt.startswith("---\n") or txt.startswith("---\r\n")):
            errors.append(f"Missing YAML frontmatter: {rel}")
            end_fm = -1
        else:
            end_fm = txt.find("\n---", 3)
            if end_fm == -1:
                errors.append(f"Unclosed YAML frontmatter: {rel}")

        fm_part = txt[:end_fm + 4] if end_fm != -1 else ""
        body_part = strip_code(txt[end_fm + 4:] if end_fm != -1 else txt)
        if re.search(r"^cert:\s*\S+", fm_part, flags=re.M):
            cert_tagged += 1

        for raw_link in re.findall(r"!?\[\[([^\]]+)\]\]", fm_part + "\n" + body_part):
            resolved = resolve_target(raw_link)
            if resolved is None:
                errors.append(f"Broken wikilink/embed in [{rel}]: [[{raw_link}]]")
            elif resolved != "SELF" and resolved.endswith(".md") and resolved != rel:
                outbound[rel].add(resolved)
                inbound[resolved].add(rel)
                # Anti-hairball check: content notes shouldn't link back to Dashboard.md
                if (
                    os.path.basename(resolved) == "Dashboard.md"
                    and not rel.startswith("00")
                    and not rel.endswith("MOC.md")
                    and not rel.startswith("90")
                ):
                    dashboard_backlinks.append(rel)

    if dashboard_backlinks:
        warnings.append(
            f"Anti-hairball warning: {len(dashboard_backlinks)} content notes link back to Dashboard.md "
            f"(first 5: {dashboard_backlinks[:5]})"
        )

    # 3. Check orphans & dead-ends
    for rel in sorted(inbound.keys()):
        if len(inbound[rel]) == 0 and os.path.basename(rel) not in ("Dashboard.md", "Home.md"):
            errors.append(f"Orphan note (0 inbound links): {rel}")
        if len(outbound[rel]) < 1 and not rel.startswith("90"):
            errors.append(f"Dead-end note (0 outbound links): {rel}")

    # 4. Validate all .canvas files (JSON, unique IDs, file targets, internal wikilinks, z-order)
    for rel, full in sorted(all_files.items()):
        if not rel.endswith(".canvas"):
            continue
        try:
            data = json.loads(open(full, "r", encoding="utf-8").read())
            node_ids = set()
            seen_non_group = False
            for n in data.get("nodes", []):
                nid = n["id"]
                if nid in node_ids:
                    errors.append(f"Duplicate node ID in {rel}: {nid}")
                node_ids.add(nid)
                ntype = n.get("type")
                if ntype == "group":
                    if seen_non_group:
                        warnings.append(f"Canvas z-order warning in {rel}: group {nid} placed after non-group node")
                else:
                    seen_non_group = True
                if ntype == "file":
                    fpath = n.get("file", "")
                    if fpath not in all_files:
                        errors.append(f"Broken file node in canvas {rel}: {fpath}")
                elif ntype == "text":
                    for raw_link in re.findall(r"!?\[\[([^\]]+)\]\]", n.get("text", "")):
                        if resolve_target(raw_link) is None:
                            errors.append(f"Broken wikilink inside canvas text node {rel}: [[{raw_link}]]")
            for e in data.get("edges", []):
                if e["fromNode"] not in node_ids or e["toNode"] not in node_ids:
                    errors.append(f"Dangling edge in canvas {rel}: {e['id']}")
        except Exception as exc:
            errors.append(f"Invalid JSON in canvas {rel}: {exc}")

    # 5. Validate all .base files
    for rel, full in sorted(all_files.items()):
        if rel.endswith(".base"):
            btxt = open(full, "r", encoding="utf-8").read()
            if "views:" not in btxt or "- type:" not in btxt:
                errors.append(f"Malformed .base file: {rel}")

    # 6. Validate .obsidian JSON configs & fast-startup plugin discipline
    obs = os.path.join(vault, ".obsidian")
    if os.path.isdir(obs):
        for jname in ("app.json", "appearance.json", "community-plugins.json", "core-plugins.json", "graph.json"):
            jpath = os.path.join(obs, jname)
            if os.path.exists(jpath):
                try:
                    json.loads(open(jpath, "r", encoding="utf-8").read())
                except Exception as exc:
                    errors.append(f"Invalid JSON in .obsidian/{jname}: {exc}")

        cp_path = os.path.join(obs, "community-plugins.json")
        if os.path.exists(cp_path):
            cp = json.loads(open(cp_path, "r", encoding="utf-8").read())
            total_js_kb = 0
            for pid in cp:
                pdir = os.path.join(obs, "plugins", pid)
                mjs = os.path.join(pdir, "main.js")
                if not (os.path.exists(os.path.join(pdir, "manifest.json")) and os.path.exists(mjs)):
                    errors.append(f"Enabled plugin missing manifest.json or main.js: {pid}")
                else:
                    sz_kb = os.path.getsize(mjs) / 1024
                    total_js_kb += sz_kb
                    if sz_kb > 1500:
                        warnings.append(f"Heavy startup plugin detected ({sz_kb:.0f} KB main.js): {pid}")
            print(f"Enabled verified community plugins: {len(cp)} ({total_js_kb:.0f} KB total main.js) -> {cp}")
            if len(cp) > 12:
                warnings.append(f"High enabled plugin count ({len(cp)}): review startup latency budget")

    md_notes = [r for r in all_files if r.endswith(".md")]
    total_edges = sum(len(v) for v in outbound.values())
    avg_out = total_edges / max(len(md_notes), 1)
    print(f"Markdown notes: {len(md_notes)} (cert-tagged: {cert_tagged})")
    print(f"Total internal note-to-note graph edges: {total_edges} (avg outbound: {avg_out:.1f})")

    if warnings:
        print("\nWARNINGS:")
        for w in warnings:
            print("  [WARN]", w)

    if errors:
        print("\nFAILED CHECKS:")
        for err in errors:
            print("  [ERROR]", err)
        return 1

    print("\nALL E2E VAULT HEALTH CHECKS PASSED (0 ERRORS, 0 BROKEN LINKS, 0 ORPHANS, 0 LOOSE FILES)!")
    return 0


def main():
    # Windows consoles default to a legacy code page; non-Latin note names (Arabic, CJK) would crash print().
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Deterministic Obsidian Vault E2E Auditor")
    parser.add_argument("--vault", required=True, help="Absolute path to the Obsidian vault")
    args = parser.parse_args()
    sys.exit(audit_vault(args.vault))


if __name__ == "__main__":
    main()
