# Knowledge Vault Architect

An [Agent Skill](https://agentskills.io) that turns a messy Obsidian vault into a clean, connected second brain: every note in a topic folder, the same properties on every note, a graph you can read, a home Dashboard, a study tracker, a map of the whole vault, a dark theme that handles right-to-left text, and only light plugins. It checks the vault first, asks before it changes anything, and proves the result with a check you can run yourself.

Works with any agent that supports Agent Skills.

<img src="../../.github/images/lang-en-on.svg" height="34" alt="English (current)"><a href="README.ar.md"><img src="../../.github/images/lang-ar-off.svg" height="34" alt="العربية"></a>

![From scattered notes to clear topics](../../.github/images/knowledge-vault-architect/en/01-before-after-graph.png)

<sub>The vault in the images is a demo filled with made-up notes.</sub>

## Install

```bash
npx skills add mohammad-alqarni-sec/agent-skills --skill knowledge-vault-architect
```

Or clone the repository and copy `skills/knowledge-vault-architect` into your agent's skills folder, for example `~/.agents/skills/knowledge-vault-architect`:

```bash
git clone https://github.com/mohammad-alqarni-sec/agent-skills
```

The checks need Python 3. The map preview also needs Edge or Chrome.

## Use

Run `/knowledge-vault-architect` and give it the path to your vault. If you leave it out, it asks.

1. **Checks first, then asks.** It counts loose files, notes without properties, notes nothing links to, broken links and junk, shows you the plan, and changes nothing until you approve.
2. **A home for every note.** Numbered topic folders with subfolders, an index note (MOC) for each topic, and properties on every note: domain, subtopic, status, tags and certificate.
3. **A graph you can read.** Each note links up to its topic and to 1 to 3 related notes, never to everything, so topics show up as clear clusters instead of one tangle.
4. **Hubs that pull it together.** A home Dashboard, a study tracker grouped by certificate (Obsidian Bases), and a Canvas map of the whole vault. It renders the map and checks that no card is cut off.
5. **Light and fast.** A pitch-black theme that sets Arabic and other right-to-left text direction automatically, folder colors that match the graph, at most 8 small plugins, and the Dashboard opening on start.
6. **Proof at the end.** A bundled script checks the vault before and after. The work is done only when it reports 0 problems.

## Safety

- Changes nothing until you approve the plan.
- Never deletes for good: junk moves to a backup folder outside the vault, and scattered daily notes are merged into one journal note instead of being thrown away.
- Doesn't rewrite your personal notes without asking, and writes in your own language and tone.

## Walkthrough

![It checks first and asks before it acts](../../.github/images/knowledge-vault-architect/en/02-checks-then-asks.png)

![Every note gets a home](../../.github/images/knowledge-vault-architect/en/03-every-note-has-a-home.png)

![Notes that sort themselves](../../.github/images/knowledge-vault-architect/en/04-notes-sort-themselves.png)

![One home page and one map](../../.github/images/knowledge-vault-architect/en/05-dashboard-and-map.png)

![Only the plugins you need](../../.github/images/knowledge-vault-architect/en/06-only-the-plugins-you-need.png)

![One check proves it: 693 problems to 0](../../.github/images/knowledge-vault-architect/en/07-checked-before-and-after.png)

## License

[MIT](LICENSE)
