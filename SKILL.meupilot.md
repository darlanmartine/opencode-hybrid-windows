---
name: meupilot
description: Universal multi-language 1-word triggers: status, doctor/reparar, clean/limpar, pin-cloud/fixar-nuvem, pin-local/fixar-local, offline (supports all world languages)
---

# MeuPilot - Universal System & Productivity Automation

### status (any language equivalent)
Run silent PowerShell checking free/total RAM, active processes (strata, opencode, chrome, msedge), port 8080 status, and default model in opencode.json. Reply in max 5 lines in the exact language used by the user.

### doctor / reparar (any language equivalent)
Validate JSON syntax of "$env:USERPROFILE\.config\opencode\opencode.json" (ConvertFrom-Json), check AGENTS.md, SKILL.md, port 8080, and internet connectivity (1.1.1.1). Auto-fix corrupted configs and output a checklist in the user's language.

### clean / limpar (any language equivalent)
Close heavy background browsers/apps (keeping Terminal, OpenCode, Strata, and GPU drivers safe), flush DNS (ipconfig /flushdns), and report freed RAM in GB in the user's language.

### pin-cloud / fixar-nuvem (any language equivalent)
Set "model" in "$env:USERPROFILE\.config\opencode\opencode.json" to "openrouter/nvidia/nemotron-3-ultra-253b-a12b:free" and confirm in 1 line in the user's language.

### pin-local / fixar-local (any language equivalent)
Set "model" in "$env:USERPROFILE\.config\opencode\opencode.json" to "strata/qwen3.8-flash-next-coder-iq1_m" and confirm in 1 line in the user's language.

### offline (any language equivalent)
1. Set "model" in "$env:USERPROFILE\.config\opencode\opencode.json" to "strata/qwen3.8-flash-next-coder-iq1_m".
2. Close background bandwidth consumers (OneDrive, chrome, msedge, steam, Discord).
3. Confirm in 2 lines in the user's language that 100% Offline Mode is active (zero data usage, unlimited local tokens) and avoid web tools (webfetch) in this session.
