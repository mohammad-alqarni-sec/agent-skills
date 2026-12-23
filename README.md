# Agent Skills

A collection of [Agent Skills](https://agentskills.io) for security labs, Windows incident triage, Obsidian vaults and browser bookmarks. Each skill lives in its own folder with its own guide, and you can install only the ones you need.

<img src=".github/images/lang-en-on.svg" height="34" alt="English (current)"><a href="README.ar.md"><img src=".github/images/lang-ar-off.svg" height="34" alt="العربية"></a>

## Skills

| Skill | What it does | Needs |
|---|---|---|
| [Windows Incident Triage](skills/windows-incident-triage/) | Finds and removes malware on a Windows PC, with your approval | PowerShell on Windows 10 or 11 |
| [Cyber Lab Mentor](skills/cyber-lab-mentor/) | Coaches you through security labs with hints, not answers | Nothing extra |
| [Knowledge Vault Architect](skills/knowledge-vault-architect/) | Turns a messy Obsidian vault into a connected second brain | Python 3, plus Edge or Chrome for the map preview |
| [Browser Bookmark Curator](skills/browser-bookmark-curator/) | Cleans up browser bookmarks without losing a link | Python 3.8+ |

### Windows Incident Triage

Checks a slow or suspicious Windows PC for malware, backdoors and RATs. It starts with read-only commands, explains every finding, asks before it removes anything, re-checks to prove the removal and writes an incident report.

[Read the guide](skills/windows-incident-triage/README.md)

### Cyber Lab Mentor

Works with you through TryHackMe, Hack The Box, LetsDefend and other labs using small, numbered hints. It keeps you on static analysis only, checks your intermediate results and saves the method as a reusable note when you finish.

[Read the guide](skills/cyber-lab-mentor/README.md)

### Knowledge Vault Architect

Checks an Obsidian vault first, then, with your approval, sorts every note into topic folders, adds consistent properties and links, builds a home Dashboard, a study tracker and a map of the vault, and proves the result with a check you can run yourself.

[Read the guide](skills/knowledge-vault-architect/README.md)

### Browser Bookmark Curator

Turns a cluttered bookmarks bar into a few clean folders in Firefox, Chrome, Edge, Brave or Vivaldi. It backs up before every write and, on Firefox, can keep things tidy with a weekly job.

[Read the guide](skills/browser-bookmark-curator/README.md)

## Install

Choose skills from a list:

```bash
npx skills add mohammad-alqarni-sec/agent-skills
```

Or install one by name:

```bash
npx skills add mohammad-alqarni-sec/agent-skills --skill cyber-lab-mentor
```

You can also clone the repository and copy a folder from `skills/` into your agent's skills folder, for example `~/.agents/skills/`.

## License

[MIT](LICENSE)
