---
name: knowledge-vault-architect
description: >-
  Organize, audit and restyle an Obsidian vault into a clean, fast, connected second brain.
  Checks the vault first and asks before changing anything, then moves every note into
  numbered topic folders with subfolders, adds consistent properties and a few meaningful
  links, keeps the graph readable, builds a home Dashboard, a native Bases tracker grouped
  by certificate or exam, and a Canvas map checked for clipped cards, applies a pitch-black
  theme with right-to-left (Arabic) support, trims plugins to a light set for fast startup,
  and proves the result with a vault audit script and a rendered canvas preview. Use when
  the user asks to organize, clean up, restructure, audit, style or speed up an Obsidian
  vault or a folder of Markdown notes.
---

# Knowledge Vault Architect

Use this skill to audit, organize, design, debug, speed up or maintain an Obsidian vault (or any Markdown knowledge base) as a fast, visually clean, connected second brain.

## Bundled references and scripts

Load the references when needed, and run the scripts before every delivery:

- [references/obsidian-formats-and-bases.md](references/obsidian-formats-and-bases.md): Obsidian Flavored Markdown, native Bases (`.base`) grouped by `cert:`, the compass JSON Canvas (`.canvas`) layout and anti-clipping rules, Obsidian CLI, Defuddle and Knap.
- [references/lint-ui-and-rtl.md](references/lint-ui-and-rtl.md): graph topology rules, the pitch-black palette, right-to-left and mixed-language rules, certificate indexing, fast-startup plugin rules and Windows cloud-sync hygiene.
- `scripts/verify_vault_e2e.py` (`--vault <path>`): deterministic vault audit. Checks broken wikilinks and embeds, orphans, loose and homeless notes, YAML/JSON validity, plugin files and graph density.
- `scripts/render_canvas.py` (`--vault <path> --canvas <path> --out <png>`): renders a `.canvas` with a headless Chromium browser (Edge or Chrome) and reports every card whose content overflows (`CLIPPED`), for visual inspection.

---

## 1. Core principles

1. **Every note has a home, in topic folders:**
   - Never leave content notes loose in the vault root or at the top of a domain folder.
   - Use numbered pillars: `00 - Navigation & Dashboards`, `01`–`08` for subject domains, `09 - Inbox & Tasks`, `90 - Templates & Workflows`, `99 - Attachments & Assets`.
   - Put every content note in a topic subfolder (for example `01 - Data Analytics/SQL/`, `01 - Data Analytics/Visualization/`). Only each domain's `MOC` sits at the domain root.
   - Name folders after topics, not vendors or products (`Cloud Computing`, not `AWS`), unless the user asks for vendor grouping.
   - **No unrequested scaffolding:** never create daily notes, empty drawings or placeholder folders unless the user asks.

2. **A readable graph (signal over noise):**
   - **Never put `[[Dashboard]]` in content note breadcrumbs.** Linking every note back to the Dashboard turns the graph into one star-shaped hairball. A content note's breadcrumb links only up to its own domain MOC (`up: "[[Domain MOC]]"`).
   - **Never link every MOC to every other MOC**, and never link every note to a big cheat sheet or roadmap.
   - Keep `related:` short and real: **1 to 3 direct links** per note (`Concept` ↔ `How-to` ↔ `Tool` ↔ `Project`).
   - Filter the admin folders (`00`, `09`, `90`, and `08` when it only holds roadmaps) out of the default `graph.json` search, and use wide spacing (`repelStrength` about `17.5`, `linkDistance` about `270`, `centerStrength` about `0.28`) so real topic clusters stand out.

3. **Certificate and exam revision (four entry points kept in sync):**
   - When renaming folders or writing translated display names, **never remove official certificate, exam or standard names** (`AWS Certified Cloud Practitioner`, `Google Data Analytics`, `CompTIA Security+`, `PMP`, `ISO/IEC 27001`, and so on).
   - Index exam material in four places, so any exam's notes are one click away:
     1. A flat `cert:` property on every exam-aligned note.
     2. A `groupBy: note.cert` view in a native Bases tracker (`Study Tracker.base`, view `By certificate`).
     3. A separate certificate column in the Dashboard, the domain MOCs, the roadmap and the task list.
     4. A certificate card in the Canvas map.
   - **Mixed-language rule:** never transliterate official certificate names, and never mix left-to-right terms inside a right-to-left sentence. Put English codes in their own table column, on their own line, or in a code block.

4. **Native features first, fast startup:**
   - Obsidian 1.15+ shows `Slow startup time detected.` when plugin loading plus the opening behavior takes longer than 20 seconds.
   - Prefer core features to heavy plugins:
     - `.obsidian/app.json` `"openBehavior": "file:<Dashboard.md>"` instead of the `homepage` plugin (no plugin boot, and no `data.json` schema crashes between its v4 and v5).
     - Native **Bases** (`.base`) instead of `dataview` (~2.3 MB) wherever a structured view is enough.
     - Native **Canvas** (`.canvas`) instead of `obsidian-excalidraw-plugin` (~4.9 MB), unless the user draws by hand.
     - `note-toolbar` instead of `editing-toolbar` (~1.7 MB). Don't keep `obsidian-linter` (~1.0 MB) always on when the audit script covers bulk formatting.
   - Keep community plugins to **8 or fewer light, verified plugins**: `obsidian-minimal-settings`, `obsidian-style-settings`, `templater-obsidian`, `omnisearch`, `obsidian-tasks-plugin`, `obsidian-icon-folder`, `note-toolbar`, `tag-wrangler`.
   - **Cloud-synced vaults on Windows (OneDrive):** online-only placeholder files in `.obsidian/plugins` stall startup. Pin the vault folder locally (`attrib +P -U /S /D`).

5. **Canvas maps are checked visually:**
   - **Never embed whole MOC files (`type: "file"`) in small canvas cards.** Tables and long notes get clipped into unreadable scroll boxes.
   - Build maps from purpose-written `type: "text"` cards in a **symmetric four-wing compass layout** around a central hub card, with straight, non-crossing arrows (one arrow from the hub to each group, plus a few arrows inside groups).
   - **Never ship a `.canvas` from JSON alone.** Render it with `scripts/render_canvas.py`, open the PNG and look at it: **0 clipped cards, 0 crossing arrows, 0 scrambled right-to-left text, and even spacing.**

6. **Keep the user's voice, use a pitch-black look:**
   - Write in the vault's own language and tone. Never rewrite the user's personal notes without approval.
   - Default dark look: **pitch-black surfaces** (`#09090b` / `#050507`, no blue tint) with **deep matte accent colors** per domain (no neon, no pale pastels), applied the same way in the Minimal theme settings, the CSS snippet, the graph color groups and the canvas colors.

---

## 2. Pipeline

### Phase 1: Audit and plan
1. If the user did not give the vault path, ask for it before anything else.
2. Run `python scripts/verify_vault_e2e.py --vault "<vault_path>"` and inventory:
   - Loose root files, homeless notes, junk and temporary files (`.pytest_cache`, stray tool folders, duplicate media such as `file 1.png`, 0-byte stubs, unwanted daily notes or blank drawings).
   - Broken `[[wikilinks]]` and `![[embeds]]`, orphan notes, and hub notes linked from more than half the vault.
   - `.obsidian/` health: number of startup plugins and their `main.js` sizes (flag anything over 1 MB), `openBehavior` vs. the `homepage` plugin, cloud placeholder flags, `appearance.json`, and the `graph.json` filter and colors.
3. Report the findings grouped by type with counts (loose and homeless files, notes without properties, orphans, broken links, junk to clear), then present the change plan: target folders, properties and links, hubs (Dashboard, tracker, map), and exactly what will be merged or moved out. **Wait for the user's approval before moving, renaming, merging or purging anything.**

### Phase 2: Folders and cleanup
1. Move approved junk into a backup folder outside the vault; never hard-delete (on Windows, clear the read-only flag, `stat.S_IWRITE`, before moving files out of OneDrive folders). Merge scattered daily notes into one journal log note instead of discarding them, and deduplicate attachments into `99 - Attachments & Assets/<Category>/`.
2. Move every content note into a topic subfolder under its numbered domain (`01`–`09`), with each domain's `MOC` at the domain root.
3. Repair broken links, and fill approved empty stubs in the user's voice.

### Phase 3: Properties, links and views
1. Add flat YAML properties: `type`, `domain`, `subtopic`, optional `cert`, `status`, `tags`, `aliases`, `up`, `related`, `created`, `updated`.
2. Point every content breadcrumb to its domain MOC (never `[[Dashboard]]`) and keep 1 to 3 strong `related:` links per note.
3. Build the four certificate entry points: `cert:` properties, `Study Tracker.base#By certificate`, certificate columns in the Dashboard, MOC and task tables, and a certificate card in the canvas.
4. Write native `.base` views and a four-wing compass `.canvas` map with `type: "text"` cards and straight arrows.

### Phase 4: Look, plugins and startup
1. Set the Minimal theme (`minimal-dark-black`) and `.obsidian/snippets/second-brain-ui.css` (`#09090b` / `#050507` surfaces, matte folder colors, `unicode-bidi: plaintext` for right-to-left text, code blocks always left-to-right).
2. Set `.obsidian/app.json` (`openBehavior`, `alwaysUpdateLinks: true`) and `.obsidian/graph.json` (admin folder filter, matte `colorGroups`, wide spacing).
3. Trim `community-plugins.json` to 8 or fewer light plugins (check that `manifest.json` and `main.js` exist and that each `data.json` is valid), and pin cloud-synced vaults locally if needed.

### Phase 5: Two checks before finishing
Both checks must pass with **0 defects**:
1. **Vault audit:**
   ```bash
   python scripts/verify_vault_e2e.py --vault "<vault_path>"
   ```
   Expect `0` broken links and embeds, `0` orphans, `0` loose or homeless files, all YAML/JSON valid, plugin files present, and healthy graph numbers.
2. **Canvas preview:**
   ```bash
   python scripts/render_canvas.py --vault "<vault_path>" --canvas "<canvas_path>" --out "<preview.png>"
   ```
   Open `<preview.png>` and check: `0` `CLIPPED` badges, no arrow crossing text, even card sizes, clean right-to-left alignment. Fix and re-render until it is clean.
   The headless preview approximates Obsidian's fonts, so it can pass a card that Obsidian clips (a table card came out 17px short in the real app). When Obsidian is available, open the canvas there too and confirm no card's content is taller than the card; give table cards about 15% extra height.
