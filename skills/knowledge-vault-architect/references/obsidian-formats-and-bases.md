# Obsidian Formats, Native Bases, Compass Canvas and CLI

Builds on the format guides in [obsidianmd/obsidian-skills](https://github.com/obsidianmd/obsidian-skills) (Obsidian Markdown, Bases, JSON Canvas, Obsidian CLI, Defuddle, Knap), with added rules for canvas layout and certificate indexing.

---

## 1. Obsidian Flavored Markdown

- **Internal vs. external links:** use `[[Note Name]]` or `[[Note Name|Display Text]]` for vault files (Obsidian updates them on rename). Use `[Text](https://...)` only for web URLs.
- **Links resolve by file name, not alias:** a bare `[[Alias]]` stays unresolved. Write `[[Actual File Name|Alias Text]]`.
- **Wikilinks inside tables (important):** escape the alias pipe as `[[Note Name\|Display Text]]` so it does not split the cell, and leave a blank line before every table.
- **Clean right-to-left display names:** in mixed Arabic/English vaults, keep the link text fully Arabic (`[[SQL Basics\|أساسيات قواعد البيانات]]`) and put the English name or exam code in its own table column or on its own line.
- **Code blocks are not indexed:** links inside fenced code blocks (`` ``` ``) are ignored by Obsidian.
- **Embeds:** `![[Note#Heading]]`, `![[image.png|480]]`, `![[Database.base#View Name]]`, `![[Map.canvas]]`.
- **Foldable callouts:** `> [!tip]+ Expanded title` or `> [!faq]- Collapsed title`.
- **Clickable Mermaid nodes:** add `class NodeID internal-link;` in a `mermaid` diagram to make a node a vault link.

---

## 2. Native Obsidian Bases (`.base`)

A `.base` file, or an inline ```` ```base ```` block, holds YAML that defines native database views (`table`, `cards`, `list`) with no plugin JavaScript, so it loads much faster than Dataview.

### Pitfalls
1. **The `note.` prefix in top-level `properties:`:** note properties there must be written `note.cert:`, `note.status:` and so on, or `displayName` is silently ignored. In `order`, `filters`, `sort` and `groupBy`, both `cert` and `note.cert` work.
2. **YAML quoting:** wrap formulas that contain double quotes in single quotes:
   `status_badge: 'if(status == "evergreen", "✅ Reference", "🔄 In progress")'`
   Quote any `displayName` that contains a colon or other YAML characters.
3. **Date math:** subtracting two dates returns a `Duration`, not a number. Read `.days` before `.round(0)`:
   `days_old: '(now() - file.mtime).days.round(0)'`
4. **Empty values:** guard optional properties (`if(cert, cert, "—")`) and filter out empty values before grouping (`- 'cert != ""'` or `- 'note.cert'`).
5. **Sort direction:** must be uppercase `ASC` or `DESC`.

### Certificate tracker pattern (`Study Tracker.base`)
Display names can be in the vault's language.
```yaml
filters:
  and:
    - 'file.ext == "md"'
    - not:
        - 'file.inFolder("90 - Templates & Workflows")'

formulas:
  updated_fmt: 'file.mtime.format("YYYY-MM-DD")'

properties:
  file.name:
    displayName: "Note"
  note.cert:
    displayName: "Certificate"
  note.domain:
    displayName: "Domain"
  note.subtopic:
    displayName: "Subtopic"
  note.status:
    displayName: "Status"
  formula.updated_fmt:
    displayName: "Updated"

views:
  - type: table
    name: "By certificate"
    filters:
      and:
        - 'note.cert'
    groupBy:
      property: cert
      direction: ASC
    sort:
      - property: domain
        direction: ASC
      - property: file.name
        direction: ASC
    order:
      - file.name
      - domain
      - subtopic
      - status
      - formula.updated_fmt
```

---

## 3. Compass JSON Canvas (`.canvas`) layout and visual checks

### Never do this
1. **No `type: "file"` nodes for whole MOC pages in small cards:** an embedded MOC with tables easily runs past `1000px` and gets clipped (`CLIPPED 1129>216`) with ugly scroll bars.
2. **No arrows routed across other cards:** long diagonal arrows cut through neighboring titles and labels.
3. **No English exam names inside right-to-left bullets:** use an English-only pill bar (`` `SQL` • `Python` • `Tableau` ``) or a two-column table (certificate | quick review) inside the card.

### Compass layout (four wings around a central hub)
- **Stacking order:** put all `type: "group"` nodes first in the `nodes` array, then all `type: "text"` cards.
- **Line up midpoints for straight arrows:**
  - The vertical midpoints (`y + height / 2`) of the left and right groups match the hub card's vertical midpoint, so horizontal arrows are straight.
  - The horizontal midpoints (`x + width / 2 = 0`) of the top and bottom groups match the hub (`x = -width / 2`), so vertical arrows are straight.
- **Arrow budget:** one arrow from the hub to each of the four groups (`top`, `bottom`, `left`, `right`), plus 1 or 2 arrows inside a group for a real workflow (for example `Inbox` → `Active Tasks`).
- **Card sizes (no clipping, no empty voids):**
  - Width: `540–640px` per text card (`640px` when it holds a two-column table).
  - Height: the rendered text height plus `45–60px` of breathing room (no `150px+` empty black areas).
  - Use explicit dark matte hex colors (for example `#1b4d57`, `#1e4d3b`, `#5c1f28`, `#593e18`, `#1f3a57`) instead of the bright presets `"1"`–`"6"`.
- **Visual check (required):**
  - Run `python scripts/render_canvas.py --vault "<vault>" --canvas "<canvas>" --out "<preview.png>"`, then open the PNG and look at it.
  - Expect **0 `CLIPPED` cards**, **0 arrows over labels**, and clean right-to-left and left-to-right text before shipping.

---

## 4. Obsidian CLI, Defuddle and Knap

- **Obsidian CLI** (when the CLI is enabled and the app is running):
  - `obsidian vault="<Name>" search query="term"`
  - `obsidian rename path="old/path.md" name="New Name"` (updates links)
  - `obsidian plugin:reload id=<plugin-id>` / `obsidian dev:errors`
- **Web page to note with Defuddle and Knap:**
  - `defuddle parse <url> --md --json | knap render template.md --data - -o note.md`
