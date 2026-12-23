# Cyber Lab Mentor

An [Agent Skill](https://agentskills.io) that coaches you through hands-on security labs and CTF rooms with small hints instead of answers, keeps you on static analysis only, and saves the method as a reusable cheat sheet when you finish.

Works with any agent that supports Agent Skills, on any platform: TryHackMe, Hack The Box, LetsDefend, OffSec, CyberDefenders, INE and others.

<img src="../../.github/images/lang-en-on.svg" height="34" alt="English (current)"><a href="README.ar.md"><img src="../../.github/images/lang-ar-off.svg" height="34" alt="العربية"></a>

![One mentor for any security lab](../../.github/images/cyber-lab-mentor/en/01-any-platform.png)

<sub>The walkthrough uses the Masquerade room on TryHackMe. Every answer, key, address and flag is hidden, and the account shown is fake. Platform names and logos belong to their owners.</sub>

## Install

```bash
npx skills add mohammad-alqarni-sec/agent-skills --skill cyber-lab-mentor
```

Or clone the repository and copy `skills/cyber-lab-mentor` into your agent's skills folder, for example `~/.agents/skills/cyber-lab-mentor`:

```bash
git clone https://github.com/mohammad-alqarni-sec/agent-skills
```

## Use

Run `/cyber-lab-mentor`, then tell it the platform, the room, the question you are stuck on and what you already tried. If you leave something out, it asks.

1. **Hints by question number.** Each hint is labelled, for example *Question 4, hint 1*. The first hint only points a direction. It gets more specific only if you are still stuck.
2. **Checked against published write-ups.** It reads public walkthroughs to order its hints, without passing on their answers.
3. **Checks your work.** Share a string, hash, key or hex slice and it tells you if it is right, or which small step went wrong.
4. **A note at the end.** When you finish, it writes a Markdown note with the attack flow, an "if you see this, do that" cheat sheet and your findings. If you keep notes in Obsidian or another Markdown vault, it follows your existing format.

## Safety

- Static analysis only. It never runs lab scripts, payloads or decrypted files, even if you ask, and gives you the static route to the same answer instead.
- No flags, keys or final answers unless you ask for the full solution.
- Starts with general filters you still have to search through, not filters that jump straight to the answer.

## Walkthrough

![Bring the room and the question number](../../.github/images/cyber-lab-mentor/en/02-the-room.png)

![Get a hint, not the answer](../../.github/images/cyber-lab-mentor/en/03-ask-for-a-hint.png)

![You still do the search yourself](../../.github/images/cyber-lab-mentor/en/04-wireshark.png)

![Know what a correct result looks like](../../.github/images/cyber-lab-mentor/en/05-cyberchef.png)

![It won't run the payload, even if you ask](../../.github/images/cyber-lab-mentor/en/06-never-run-it.png)

![A note you can reuse in the next lab](../../.github/images/cyber-lab-mentor/en/07-playbook-note.png)

## License

[MIT](LICENSE)
