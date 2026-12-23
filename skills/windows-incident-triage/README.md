# Windows Incident Triage

An [Agent Skill](https://agentskills.io) that checks a slow or suspicious Windows PC for malware, backdoors and RATs, removes what it confirms only after you approve, proves the removal, and writes an incident report.

Works with any agent that supports Agent Skills and can run PowerShell on Windows 10 or 11.

<img src="../../.github/images/lang-en-on.svg" height="34" alt="English (current)"><a href="README.ar.md"><img src="../../.github/images/lang-ar-off.svg" height="34" alt="العربية"></a>

![The agent is asked to run the skill on a slow PC](../../.github/images/windows-incident-triage/en/01-request.png)

<sub>All images come from a simulation on a test machine: a harmless fake backdoor planted on a test machine and removed afterwards. No real malware was used.</sub>

## Install

```bash
npx skills add mohammad-alqarni-sec/agent-skills --skill windows-incident-triage
```

Or clone the repository and copy `skills/windows-incident-triage` into your agent's skills folder, for example `~/.agents/skills/windows-incident-triage`:

```bash
git clone https://github.com/mohammad-alqarni-sec/agent-skills
```

## Use

Run `/windows-incident-triage` or just describe the problem, for example *"my PC is slow and the fan never stops, check it for a backdoor"*. The agent works in four phases:

1. **Hunt, read-only.** Processes and their command lines, listening ports and connections, scheduled tasks, services, Run keys, startup folders, Defender exclusions, local accounts and leftover files. Suspicious files are inspected as text and never run.
2. **Explain and remove.** It sorts every finding into confirmed threat, suspicious or harmless, explains each one in plain words, and asks before it stops, deletes or removes anything. Then it re-checks to prove each item is gone.
3. **Harden.** It flags security gaps it found, such as broad Defender exclusions or disabled real-time protection, and separates optional bloatware from real threats.
4. **Report.** A formal incident report with a summary, timeline, root cause, indicators, impact, actions taken, verification evidence and prevention steps, saved in your working folder.

## Safety

- Starts with read-only commands only.
- Asks before ending a process, deleting a file, or removing a task, service, Run key or Defender exclusion.
- Never turns off Microsoft Defender real-time protection.
- Never runs unknown binaries or downloaded cleanup scripts.
- Re-checks after every removal instead of assuming it worked.

## Walkthrough

The agent works through PowerShell. Task Manager and Registry Editor show the same evidence the way you would see it yourself.

![Task Manager and PowerShell show the hidden process and its open port](../../.github/images/windows-incident-triage/en/02-discovery.png)

![Registry Editor and PowerShell show the persistence entries and the Defender exclusion](../../.github/images/windows-incident-triage/en/03-persistence.png)

![The agent lists what it will remove and asks for approval](../../.github/images/windows-incident-triage/en/04-approval.png)

![Task Manager is back to normal and the PowerShell checks come back empty](../../.github/images/windows-incident-triage/en/05-verify.png)

![The finished incident report next to the chat](../../.github/images/windows-incident-triage/en/06-report.png)

## License

[MIT](LICENSE)
