# Vault Health, Readable Graph, Pitch-Black UI and Fast Startup

Tested against Obsidian 1.15.1 on Windows, including vaults synced with OneDrive.

---

## 1. Language, tone and mixed-language rules

- **Voice:** write new or filled-in notes, MOCs, dashboards and guides in the vault's existing language and tone. If the user writes in a dialect, match it. Keep it short and direct, with no textbook filler.
- **Right-to-left vaults (Arabic, Hebrew, Persian):** never mix left-to-right characters inside a right-to-left sentence. Put English terms, file paths, shortcuts and official certificate names only in:
  1. A separate table column (for example `| Certificate | Quick review |`, with the headers in the vault's language)
  2. A line of their own, or an English-only pill bar (`` `SQL` • `Python` • `Tableau` ``)
  3. A fenced code block (always `direction: ltr`)
- **Certificate names stay as they are:** never transliterate official exam, certificate or standard names (`AWS Certified Cloud Practitioner`, `Google Data Analytics`, `CompTIA Security+`, `PMP`, `ISO/IEC 27001`). Keep them intact in tables or on their own line.
- **Topic folders vs. exam labels:** name folders and sections after topics (`Cloud Computing`, or its translation), and keep the official exam name in the `cert:` property and in certificate tables, so revision stays one click away.

---

## 2. Flat YAML properties

```yaml
---
type: note | moc | tool | exercise | roadmap | project | template | dashboard | guide | log
domain: "02 - Cloud Computing"
subtopic: "Core Services"
cert: "AWS Certified Cloud Practitioner"
status: evergreen | active
tags:
  - cloud-computing/core-services
  - aws-certified-cloud-practitioner
aliases:
  - "Compute Basics"
up: "[[Cloud Computing MOC]]"
related:
  - "[[Storage Services]]"
  - "[[Cost Management]]"
created: 2026-11-05
updated: 2026-11-28
---
```
- Add `cert:` to every note that belongs to a certificate, exam, standard or course path (for example `"AWS Certified Cloud Practitioner"`, `"Google Data Analytics"`, `"PMP"`, `"ISO/IEC 27001"`).
- Always quote `"[[Wikilinks]]"` in YAML strings and lists; never use number-only tags.

---

## 3. A readable knowledge graph (`graph.json`)

### Three causes of an "everything linked to everything" graph (remove all three)
1. **Dashboard in every breadcrumb:** putting `[[Dashboard]]` in every note's top line connects the Dashboard to 100% of notes and the graph becomes a dense web. **Rule:** a content breadcrumb links only to its domain MOC (`[[Cloud Computing MOC|Cloud Computing]] › **Note title**`).
2. **MOCs linked to each other:** linking every MOC to every other MOC creates an artificial clique. **Rule:** each MOC links only down to its own subfolders and notes. Navigation across domains lives in `Dashboard.md` and `Vault Navigation Map.canvas`.
3. **Too many weak links:** linking every note to cheat sheets, or listing 6 to 10 weak `related:` links, destroys the clusters. **Rule:** keep 1 to 3 direct `related:` links per note.

### Recommended `graph.json` settings
- Hide the admin and meta folders from the default global view:
  ```json
  "search": "-path:\"00 - Navigation & Dashboards\" -path:\"09 - Inbox & Tasks\" -path:\"90 - Templates & Workflows\" -file:\"<Big Cheat Sheet>\""
  ```
  Add the certificates or roadmaps folder (`-path:"08 - ..."`) too when it only holds roadmaps.
- Use wide spacing so topic clusters separate:
  - `"showArrow": true`
  - `"centerStrength": 0.28`
  - `"repelStrength": 17.5`
  - `"linkStrength": 0.55`
  - `"linkDistance": 270`
  - `"nodeSizeMultiplier": 1.15`

---

## 4. Pitch-black surfaces and deep matte accents (no blue tint, no pastels)

- **Minimal theme settings (`obsidian-minimal-settings/data.json`):**
  - `"darkStyle": "minimal-dark-black"`, `"darkScheme": "minimal-default-dark"`, `"colorfulHeadings": false`
- **Surfaces (`.obsidian/snippets/second-brain-ui.css`):**
  - Editor and reading background: `#09090b`
  - Sidebar, title bar, ribbon and graph background: `#050507` / `#070709`
  - Cards, callouts and code blocks: `#0d0d10` to `#101013`, with `#1c1c21` borders
- **Domain accents** (sidebar folder color, canvas hex and `graph.json` `rgb` integer). Give each numbered folder one accent and reuse it everywhere:

  | Accent | Hex | `graph.json` rgb |
  |---|---|---|
  | Teal (navigation) | `#2d7d8a` | `2981258` |
  | Blue | `#3a6491` | `3826833` |
  | Green | `#2a7a5b` | `2783835` |
  | Red | `#943543` | `9712963` |
  | Purple | `#6e458f` | `7226767` |
  | Amber | `#966827` | `9857063` |
  | Rust | `#964b29` | `9849641` |
  | Indigo | `#4a549e` | `4871326` |
  | Plum (certificates) | `#873a60` | `8862304` |
  | Sea green (inbox) | `#286e68` | `2649704` |
  | Grey (templates, attachments) | `#6b7280` | `7041664` |

---

## 5. Fast startup and verified plugins (Obsidian 1.15+)

### Avoiding `Slow startup time detected.` (20-second boot timer)
Obsidian's internal 20-second (`2e4` ms) watchdog fires when plugin loading plus the opening behavior stalls. Prevent it:
1. **Use the native `openBehavior` instead of the `homepage` plugin.**
   In `.obsidian/app.json`:
   ```json
   "openBehavior": "file:00 - Navigation & Dashboards/Dashboard.md",
   "alwaysUpdateLinks": true
   ```
   *(If a vault must keep `homepage` v4.6+, its `data.json` needs `"version": 5` wrapping `"homepages": { "Main Homepage": { "value": "..." } }`, or startup crashes with `TypeError: Cannot read properties of undefined (reading 'data')`.)*
2. **Check plugin weight (`main.js` size).**
   Turn off multi-megabyte plugins unless they are used every day:
   - `obsidian-excalidraw-plugin` (~4.9 MB): use native Canvas unless drawing by hand.
   - `dataview` (~2.3 MB): use native Bases (`.base`).
   - `editing-toolbar` (~1.7 MB): `note-toolbar` covers it.
   - `obsidian-linter` (~1.0 MB): the audit script covers it.
3. **Light 8-plugin set:**
   `obsidian-minimal-settings`, `obsidian-style-settings`, `templater-obsidian`, `omnisearch`, `obsidian-tasks-plugin`, `obsidian-icon-folder`, `note-toolbar`, `tag-wrangler`.
4. **`note-toolbar` schema (`version: 20260812.1` or later):**
   Include `defaultStyles`, `mobileStyles`, `commandPosition`, `hasCommand`, and a flat `visibility: { desktop: { components: [...] }, mobile: {...}, tablet: {...}, viewMode: "all" }`.
5. **Pin OneDrive vaults locally on Windows.**
   When a vault lives in OneDrive, online-only placeholder files stall `.obsidian/plugins` reads during boot. Pin it with:
   ```powershell
   attrib +P -U "<vault_path>\*" /S /D
   ```

---

## 6. Audit and visual check

1. Run `scripts/verify_vault_e2e.py --vault "<vault>"`. It:
   - strips fenced and inline code before collecting `[[wikilinks]]`;
   - unescapes table pipes (`\|`) and expects **0 broken links or embeds** across all `.md` and `.canvas` files;
   - expects **0 orphan notes**, **0 loose or homeless files**, **100% valid YAML/JSON**, present plugin `manifest.json` and `main.js`, and healthy link density (it warns when a content note links to `Dashboard.md` or the average note has more than `10` outgoing links).
2. Run `scripts/render_canvas.py --vault "<vault>" --canvas "<canvas>" --out "<png>"`, then open the PNG and look at it:
   - expect **0 `CLIPPED` cards**, **0 crossing arrows**, clean right-to-left and left-to-right text, and even card sizes.
