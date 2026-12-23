---
name: cyber-lab-mentor
description: >-
  Hands-on cybersecurity lab and CTF mentoring workflow (TryHackMe, Hack The Box,
  LetsDefend, Blue Team Labs Online, DFIR, SOC, static malware analysis). Aligns
  with the proven methodology of published writeups, enforces static-only safety
  and zero-spoiler progressive hints, verifies each intermediate finding, and turns
  the finished lab into a reusable Markdown playbook note mapping indicators, tools,
  filters and next actions. Use when the user is working through a security lab,
  CTF room or DFIR challenge and wants hints, or asks for notes after finishing one.
---

# Cybersecurity Lab & CTF Mentor

Use this skill whenever the user is working through a hands-on cybersecurity lab, CTF room, DFIR investigation, SOC challenge or malware analysis exercise and wants progressive hints, followed by a structured study note once they finish.

---

## 1. Safety First: Static Analysis Only

- **Never execute lab artifacts, scripts or extracted payloads**, under any circumstance, even when the user asks. Decline in one line and give the static route to the same answer instead.
- Verify everything through read-only, static inspection: log viewers, packet analyzers, in-memory parsing, or browser-based decoders.
- Point the user toward safe workflows (for example `Event Viewer`, `Wireshark`, or `CyberChef` recipes that compute hashes and extract strings without writing an executable payload to disk).
- Say clearly what is safe to view and what must never be run or extracted outside an isolated virtual machine.

---

## 2. Align With the Proven Methodology, Never Spoil

- **Check published writeups first.** When the user starts or asks about a known room or lab, look up published walkthroughs to learn the canonical path and avoid dead ends.
- **Use that path to order your hints, not to give answers.** Keep flags, keys, decoded commands and final answers hidden unless the user explicitly asks for the full solution or for the post-lab note.
- **Check tool pitfalls before hinting.** Confirm exact filter syntax and UI quirks (for example `Wireshark` display filters, `CyberChef` input and output formats, `.NET` `UTF-16LE` strings, double `Base64` encoding, `IV` byte slicing) so a hint never sends the user into an avoidable trap.

---

## 3. Progressive Hint Protocol

0. **Ask only for what is missing.** If the user invokes the skill without the platform and lab name, the question number they are stuck on, or what they already tried, ask for the missing items in one short message. Then label every hint with that question number (for example *Question 4, hint 1*) so the user can match it to the lab's question list.
1. **Start high-level.** The first hint for a question only points a direction (which artifact, protocol or tool to look at). It never says where the answer sits, and it never hands over a ready filter, recipe or field name. Confirm the right starting artifact and explain how the artifacts connect (for example log file -> domain -> network capture -> payload).
2. **Tighten only when stuck.** Narrow the hint only on the step the user is stuck on:
   - Explain *why* the naive approach failed (for example searching a full URL in Wireshark instead of filtering on `http.host` or `http.request.uri`; copying bytes from `Follow > HTTP Stream` instead of `File > Export Objects > HTTP`, which corrupts the hash).
   - Start with a general filter or view that the user still has to search through (for example `http` in Wireshark, or one Event ID in Event Viewer), not a filter that isolates the exact answer record. Hand over the precise filter only if the user is still stuck after looking.
   - Give exact menu paths, filters or recipe steps in a short table, without the final answer.
3. **Validate intermediate wins.** When the user shares a string, hash, key or hex slice, check it right away and point out small mistakes (for example `To Base64` instead of `From Base64`, a wrong slice length, a missing `Delimiter: None`).
4. **Keep momentum.** Acknowledge what the user solved on their own and break long chains into small, confidence-building steps.

---

## 4. Post-Lab Playbook Note

When the user finishes the lab and asks for a note:

1. **Fit the user's notes, if they have any.**
   - If the user keeps notes in a folder or vault (Obsidian, Logseq, plain Markdown), save the note next to their other lab notes and reuse their existing frontmatter fields and linking style.
   - If they have none, produce a standalone Markdown note with a small frontmatter block (`platform`, `room`, `domain`, `difficulty`, `date`, `tags`).

2. **Concise but complete structure.** Cover every practical detail, each explained briefly:
   - **Quick info and attack flow:** a metadata table and a Mermaid flowchart of the end-to-end chain (`LR` for short chains so it fits on one screen).
   - **Stage-by-stage breakdown.** For every stage, state:
     1. **When** to use this step in future labs (the trigger).
     2. **Why** this tool or method, and why the naive alternative fails.
     3. **Indicators** to look for in logs, packets or binaries.
     4. **Exact tool, filters, menu paths and settings**, plus the traps to avoid.
   - **Indicator-to-action cheat sheet:** a table of *"If you see this -> what it means -> next action"* for future labs.
   - **Findings summary:** a compact table of the verified artifacts and answers.

3. **Check before delivering.**
   - Every internal link in the note points to a note that exists.
   - If the note is bilingual, keep each language on its own line or in its own table column, so right-to-left text renders cleanly.

---

## Scope

This skill is for educational labs, CTFs and static DFIR study only. Live incident response on a real machine and source-code security audits are out of scope; hand those to a dedicated workflow.
