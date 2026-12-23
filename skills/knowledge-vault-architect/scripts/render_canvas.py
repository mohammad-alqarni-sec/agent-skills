"""Headless Visual Screenshot Renderer & Overflow Detector for Obsidian .canvas files.

Renders a JSON Canvas 1.0 file at exact coordinates via headless Edge/Chrome,
stamps a red `CLIPPED` badge onto any card where `scrollHeight > clientHeight`,
and saves a high-resolution PNG for visual inspection.

Usage:
    python render_canvas.py --vault "<vault_path>" --canvas "<canvas_path>" --out "<preview.png>"
"""
import argparse
import html
import json
import os
import re
import subprocess
import sys

PRESET_COLORS = {
    "1": "#943543",
    "2": "#964b29",
    "3": "#966827",
    "4": "#2a7a5b",
    "5": "#2d7d8a",
    "6": "#6e458f",
}


def md_to_simple_html(md_text: str) -> str:
    if md_text.startswith("---"):
        end = md_text.find("\n---", 3)
        if end != -1:
            md_text = md_text[end + 4:].lstrip()
    lines = md_text.splitlines()
    out = []
    in_table = False

    def wl(m):
        inner = m.group(1)
        if r"\|" in inner:
            _, disp = inner.split(r"\|", 1)
        elif "|" in inner:
            _, disp = inner.split("|", 1)
        else:
            disp = inner
        return f'<span class="wl">{disp}</span>'  # input is already HTML-escaped

    for line in lines:
        s = line.strip()
        if not s:
            if in_table:
                out.append("</table>")
                in_table = False
            continue

        if s.startswith("|") and s.endswith("|"):
            if re.match(r"^\|[\s:\-|]+\|$", s):
                continue
            if not in_table:
                out.append('<table dir="auto">')
                in_table = True
            raw_cells = re.split(r"(?<!\\)\|", s.strip("|"))
            rendered_cells = []
            for c in raw_cells:
                c_html = re.sub(r"!?\[\[([^\]]+)\]\]", wl, html.escape(c.strip()))
                c_html = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", c_html)
                c_html = re.sub(r"`([^`]+)`", r"<code>\1</code>", c_html)
                rendered_cells.append(f"<td>{c_html}</td>")
            out.append("<tr>" + "".join(rendered_cells) + "</tr>")
            continue
        elif in_table:
            out.append("</table>")
            in_table = False

        s_esc = re.sub(r"!?\[\[([^\]]+)\]\]", wl, html.escape(s))
        s_esc = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s_esc)
        s_esc = re.sub(r"`([^`]+)`", r"<code>\1</code>", s_esc)

        if s.startswith("### "):
            out.append(f"<h3>{s_esc[4:]}</h3>")
        elif s.startswith("## "):
            out.append(f"<h2>{s_esc[3:]}</h2>")
        elif s.startswith("# "):
            out.append(f"<h1>{s_esc[2:]}</h1>")
        elif s.startswith("- "):
            out.append(f'<div class="li">• {s_esc[2:]}</div>')
        elif s.startswith("> "):
            out.append(f'<div class="qt">{s_esc[2:]}</div>')
        elif s.startswith("---"):
            out.append("<hr/>")
        else:
            out.append(f"<p>{s_esc}</p>")

    if in_table:
        out.append("</table>")
    return "\n".join(out)


def find_headless_browser() -> str:
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    ]
    for cand in candidates:
        if os.path.exists(cand):
            return cand
    raise RuntimeError("No headless Chromium/Chrome/Edge browser executable found!")


def render_canvas_to_png(vault_path: str, canvas_path: str, out_png: str):
    vault_path = os.path.abspath(vault_path)
    if not os.path.isabs(canvas_path):
        canvas_path = os.path.join(vault_path, canvas_path)
    out_png = os.path.abspath(out_png)
    os.makedirs(os.path.dirname(out_png), exist_ok=True)

    data = json.loads(open(canvas_path, "r", encoding="utf-8").read())
    nodes = data.get("nodes", [])
    edges = data.get("edges", [])
    if not nodes:
        raise ValueError(f"Canvas has no nodes: {canvas_path}")

    min_x = min(n["x"] for n in nodes) - 100
    min_y = min(n["y"] for n in nodes) - 100
    max_x = max(n["x"] + n["width"] for n in nodes) + 100
    max_y = max(n["y"] + n["height"] for n in nodes) + 100

    total_w = max_x - min_x
    total_h = max_y - min_y
    scale = min(2200 / total_w, 1500 / total_h, 1.0)
    vp_w = int(total_w * scale) + 40
    vp_h = int(total_h * scale) + 40

    node_map = {n["id"]: n for n in nodes}

    def anchor(n, side):
        x, y, w, h = n["x"] - min_x, n["y"] - min_y, n["width"], n["height"]
        if side == "top":
            return (x + w / 2, y)
        if side == "bottom":
            return (x + w / 2, y + h)
        if side == "left":
            return (x, y + h / 2)
        if side == "right":
            return (x + w, y + h / 2)
        return (x + w / 2, y + h / 2)

    svg_edges = []
    for e in edges:
        fn, tn = node_map.get(e["fromNode"]), node_map.get(e["toNode"])
        if not fn or not tn:
            continue
        x1, y1 = anchor(fn, e.get("fromSide", "right"))
        x2, y2 = anchor(tn, e.get("toSide", "left"))
        col = PRESET_COLORS.get(e.get("color", ""), e.get("color", "#4b8f9c"))
        fs, ts = e.get("fromSide", "right"), e.get("toSide", "left")
        c1x = x1 + (120 if fs == "right" else -120 if fs == "left" else 0)
        c1y = y1 + (120 if fs == "bottom" else -120 if fs == "top" else 0)
        c2x = x2 + (120 if ts == "right" else -120 if ts == "left" else 0)
        c2y = y2 + (120 if ts == "bottom" else -120 if ts == "top" else 0)
        svg_edges.append(
            f'<path d="M {x1} {y1} C {c1x} {c1y}, {c2x} {c2y}, {x2} {y2}" '
            f'fill="none" stroke="{col}" stroke-width="2.5" marker-end="url(#arrow)" opacity="0.85"/>'
        )
        lbl = e.get("label", "")
        if lbl:
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            svg_edges.append(
                f'<rect x="{mx - 65}" y="{my - 14}" width="130" height="26" rx="6" '
                f'fill="#09090b" stroke="{col}" stroke-width="1"/>'
            )
            svg_edges.append(
                f'<text x="{mx}" y="{my + 4}" fill="#d4d4d8" font-size="13" '
                f'text-anchor="middle" font-family="Segoe UI">{html.escape(lbl)}</text>'
            )

    divs = []
    for n in nodes:
        x, y, w, h = n["x"] - min_x, n["y"] - min_y, n["width"], n["height"]
        col = PRESET_COLORS.get(n.get("color", ""), n.get("color", "#2d7d8a"))
        ntype = n["type"]
        if ntype == "group":
            lbl = html.escape(n.get("label", ""))
            divs.append(
                f'<div class="group" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;'
                f'border-color:{col};background:{col}18;">'
                f'<div class="group-label" style="background:{col};">{lbl}</div></div>'
            )
        elif ntype == "text":
            body = md_to_simple_html(n.get("text", ""))
            divs.append(
                f'<div class="node text-node" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;'
                f'border-color:{col};">{body}</div>'
            )
        elif ntype == "file":
            fpath = os.path.join(vault_path, n["file"].replace("/", os.sep))
            raw = open(fpath, "r", encoding="utf-8", errors="replace").read() if os.path.exists(fpath) else "(Missing)"
            body = md_to_simple_html(raw[:2200])
            fname = html.escape(os.path.basename(n["file"]))
            divs.append(
                f'<div class="node file-node" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;'
                f'border-color:{col};"><div class="file-title">{fname}</div>'
                f'<div class="file-body">{body}</div></div>'
            )

    html_doc = f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><style>
* {{ box-sizing: border-box; }}
body {{ margin: 0; background: #070709; color: #d4d4d8; font-family: "Segoe UI", Tahoma, sans-serif; overflow: hidden; }}
.stage {{ position: relative; width: {total_w}px; height: {total_h}px; transform: scale({scale:.4f}); transform-origin: 0 0; margin: 20px; }}
svg.edges {{ position: absolute; left: 0; top: 0; width: {total_w}px; height: {total_h}px; pointer-events: none; z-index: 5; }}
.group {{ position: absolute; border: 2px solid; border-radius: 14px; z-index: 1; }}
.group-label {{ position: absolute; top: -32px; left: 14px; padding: 4px 14px; border-radius: 8px; font-size: 16px; font-weight: 700; color: #ececef; unicode-bidi: plaintext; }}
.node {{ position: absolute; background: #0d0d11; border: 2px solid; border-radius: 12px; padding: 14px 18px; z-index: 3; overflow: hidden; unicode-bidi: plaintext; text-align: start; font-size: 15px; line-height: 1.65; }}
.file-title {{ font-size: 12px; color: #9499a3; border-bottom: 1px solid #1e1e24; padding-bottom: 4px; margin-bottom: 8px; direction: ltr; text-align: left; }}
.node h1 {{ font-size: 19px; margin: 0 0 8px 0; color: #ececef; }}
.node h2 {{ font-size: 16px; margin: 6px 0 6px 0; color: #e2e2e7; }}
.node h3 {{ font-size: 15px; margin: 0 0 8px 0; color: #e4e4e7; border-bottom: 1px solid #1e1e26; padding-bottom: 6px; }}
.node p {{ margin: 4px 0; }}
.node .li {{ margin: 3px 0; unicode-bidi: plaintext; text-align: start; }}
.node .qt {{ background: #121217; border-inline-start: 3px solid #2d7d8a; padding: 4px 8px; margin: 4px 0; font-size: 13px; }}
.wl {{ color: #63a7b4; font-weight: 600; }}
code {{ background: #16161d; color: #c5d1dc; padding: 1px 6px; border-radius: 4px; font-family: Consolas, monospace; font-size: 13px; direction: ltr; unicode-bidi: isolate; display: inline-block; }}
table {{ width: 100%; border-collapse: collapse; font-size: 13px; margin: 8px 0; }}
td {{ border: 1px solid #23232c; padding: 5px 8px; text-align: start; unicode-bidi: plaintext; }}
hr {{ border: 0; border-top: 1px solid #22222a; margin: 8px 0; }}
.overflow-badge {{ position: absolute; bottom: 4px; left: 8px; background: #943543; color: #fff; font-size: 11px; padding: 2px 6px; border-radius: 4px; font-weight: 700; z-index: 9; }}
</style></head>
<body>
<div class="stage">
  {''.join(divs)}
  <svg class="edges" viewBox="0 0 {total_w} {total_h}">
    <defs><marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#63a7b4"/></marker></defs>
    {''.join(svg_edges)}
  </svg>
</div>
<script>
document.querySelectorAll('.node').forEach(el => {{
  if (el.scrollHeight > el.clientHeight + 6 || el.scrollWidth > el.clientWidth + 6) {{
    const b = document.createElement('div');
    b.className = 'overflow-badge';
    b.textContent = 'CLIPPED ' + el.scrollHeight + '>' + el.clientHeight;
    el.appendChild(b);
  }}
}});
</script>
</body></html>"""

    html_file = os.path.splitext(out_png)[0] + ".html"
    open(html_file, "w", encoding="utf-8").write(html_doc)

    browser = find_headless_browser()
    cmd = [
        browser,
        "--headless=new",
        "--disable-gpu",
        f"--window-size={vp_w},{vp_h}",
        f"--screenshot={out_png}",
        "file:///" + html_file.replace("\\", "/"),
    ]
    subprocess.run(cmd, check=True, timeout=30)
    print(f"Rendered screenshot: {out_png} ({vp_w}x{vp_h})")


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Render Obsidian .canvas to PNG with overflow detection")
    parser.add_argument("--vault", required=True, help="Absolute path to the Obsidian vault")
    parser.add_argument("--canvas", required=True, help="Relative or absolute path to the .canvas file")
    parser.add_argument("--out", required=True, help="Output PNG screenshot path")
    args = parser.parse_args()
    render_canvas_to_png(args.vault, args.canvas, args.out)


if __name__ == "__main__":
    main()
