---
name: windows-incident-triage
description: >-
  Structured Windows endpoint malware triage, persistence hunting, remediation, and
  incident reporting. Use when a Windows PC is unexpectedly slow or shows high CPU or RAM
  usage, or when malware, a backdoor, or a RAT is suspected. Audits processes, listening
  ports and connections, scheduled tasks, services, Run keys, Defender exclusions, accounts,
  and leftover artifacts with read-only commands first, removes confirmed threats only after
  the user approves, re-checks to prove removal, and writes a formal incident report in the
  working folder.
---

# Windows Endpoint Triage & Incident Response Workflow

Use this skill whenever the user suspects malware, a backdoor/RAT, unexplained high CPU/RAM usage, suspicious services, or wants a full Windows security health check and incident report.

## Action Boundaries

| Tier | Triage & Remediation Rule |
|---|---|
| **Always** | Start with read-only enumeration (`Get-CimInstance`, `Get-NetTCPConnection`, `Get-MpPreference`, `Get-ScheduledTask`), explain confirmed threats vs. suspicious vs. benign items in plain language first, and re-query after every removal to prove eradication. |
| **Ask Human Approval** | Before terminating running processes, deleting files, removing scheduled tasks, services, or Run keys, or purging Microsoft Defender exclusions. |
| **Never** | Disable Microsoft Defender real-time protection, execute unverified binaries or downloaded remediation scripts, or silently modify system policy outside user-approved remediation. |

---

## 1. Phase 1: Rapid Triage & Persistence Hunt (Read-Only First)
Run non-destructive PowerShell inspection commands to gather objective evidence across all common Windows persistence and abuse vectors:
1. **Active Processes & Network Connections:**
   - Inspect high-CPU/RAM or unsigned processes, command lines (look for `-WindowStyle Hidden`, `-ExecutionPolicy Bypass`, `-enc`), parent processes, listening ports, and active outbound connections (`Get-CimInstance Win32_Process`, `Get-NetTCPConnection`).
2. **Microsoft Defender Exclusions (Critical Backdoor Indicator):**
   - Check `Get-MpPreference | Select-Object ExclusionPath, ExclusionProcess, ExclusionExtension` for malicious or leftover exclusions hiding payloads. Compare them with the exclusions the user knows and approved, and ask about any entry nobody can explain.
3. **Persistence Mechanisms:**
   - Audit Scheduled Tasks (`Get-ScheduledTask`), Windows Services (`Get-CimInstance Win32_Service`), Startup Run keys (`HKCU`/`HKLM` Run & RunOnce), and Startup folders.
4. **Account & Leftover Artifact Check:**
   - Check local user accounts (`Get-LocalUser`), leftover profile folders under `C:\Users`, and remote-access tools (e.g., unauthorized RMM/RAT binaries).
5. **Payload Inspection (Read-Only, Never Execute):**
   - For files the suspicious process or persistence entries point to, check the signature (`Get-AuthenticodeSignature`) and read config or log files as text (`Get-Content`) to find command-and-control addresses and the install time.

---

## 2. Phase 2: Clear Explanation & Controlled Remediation
- **Plain-Language Diagnosis First:** Before deleting anything, explain simply what was found (confirmed malicious vs. suspicious vs. harmless bloatware) and what risk it poses.
- **Targeted Removal:**
  - Provide or execute exact, minimal remediation steps (stop process, remove scheduled task/service, delete payload, purge malicious Defender exclusions).
  - If admin privileges are required and the shell is non-elevated, give the user a clean, copy-ready Administrator PowerShell block and ask for the output to confirm execution.
- **Post-Remediation Verification (Mandatory):**
  - Never assume removal succeeded on the first command. Re-query processes, tasks, files, and Defender exclusions to prove complete eradication.

---

## 3. Phase 3: System Hygiene & Hardening Recommendations
- Distinguish cleanly between **confirmed threats** (must remove immediately) and **optional bloatware/background services** (safe to remove to free RAM/CPU).
- Flag any security gaps discovered (e.g., disabled real-time protection, overly broad Defender exclusions, weak default local accounts).

---

## 4. Phase 4: Formal Incident Report
Write the report after remediation is verified whenever a threat was confirmed, or whenever the user asks for one:
- Structure it cleanly with: Executive Summary, Timeline, Root Cause / Initial Vector, Indicators of Compromise (IOCs: paths, processes, services, exclusions), Impact Assessment, Remediation Actions Taken, Verification Evidence, and Prevention Recommendations.
- Save the final report directly inside the **current working/conversation folder** (never buried in a hidden temporary folder) and delete any redundant intermediate drafts.

---

## Scope & Related Skills

Use `windows-incident-triage` for live Windows endpoint malware triage and remediation. Educational CTF, DFIR, or static malware training labs, and source-code security audits, are out of scope; use a skill built for those tasks.
