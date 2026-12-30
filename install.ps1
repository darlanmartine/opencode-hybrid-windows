<#
.SYNOPSIS
    Universal Installer - OpenCode + Strata Hybrid (Multi-language)
.DESCRIPTION
    Configures a hybrid AI workflow (Free Cloud + Local 125B LLM), auto-language matching,
    lightweight speed skills, and 1-click Desktop shortcuts for Windows.
#>

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  OpenCode + Strata Hybrid - Universal Windows Installer  " -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan
$lang = Read-Host "Choose shortcut language / Escolha o idioma dos atalhos [1 = English | 2 = Portugues PT-BR]"

# 1. Base directories & backup
$configDir = "$env:USERPROFILE\.config\opencode"
$skillsDir = "$configDir\skills"
New-Item -ItemType Directory -Force -Path "$skillsDir\strata-turbo", "$skillsDir\meupilot" | Out-Null
if (Test-Path "$configDir\opencode.json") {
    Copy-Item "$configDir\opencode.json" "$configDir\opencode.json.bak" -Force
    Write-Host "[OK] Previous config backed up to opencode.json.bak" -ForegroundColor Yellow
}

# 2. Hybrid opencode.json (OpenRouter Free + Local Strata on port 8080)
$c = [char]58
$localUrl = "http$c//127.0.0.1$($c)8080/v1"
@"
{
  `"$schema`": `"https://opencode.ai`",
  `"provider`": {
    `"strata`": {
      `"npm`": `"@ai-sdk/openai-compatible`",
      `"name`": `"Strata Local`",
      `"options`": {
        `"baseURL`": `"$localUrl`",
        `"apiKey`": `"strata`"
      },
      `"models`": {
        `"qwen3.8-flash-next-coder-iq1_m`": {
          `"name`": `"Qwen 3.8 Coder IQ1_M (Local)`",
          `"options`": {
            `"reasoningEffort`": `"low`"
          },
          `"limit`": {
            `"context`": 32768,
            `"output`": 4096
          }
        }
      }
    }
  },
  `"model`": `"openrouter/nvidia/nemotron-3-ultra-253b-a12b:free`"
}
"@ | Set-Content -Path "$configDir\opencode.json" -Encoding UTF8
Write-Host "[OK] Hybrid opencode.json configured!" -ForegroundColor Green

# 3. Multi-language AGENTS.md (Auto-matches user language)
@"
# Global Productivity & Multi-Language Rules

## Dynamic Language Matching
- ALWAYS detect the language of the user's prompt (English, Portuguese, Spanish, etc.) and respond 100% in that exact same language.
- Translate all skill instructions, plans, code comments, and summaries into the user's active language.

## 1-Word Quick Triggers (Skill: meupilot)
- Whenever the user types 'status', 'clean', 'limpar', 'pin-cloud', 'fixar-nuvem', 'pin-local', or 'fixar-local', immediately load the 'meupilot' skill and execute the action without asking confirmation questions.
"@ | Set-Content -Path "$configDir\AGENTS.md" -Encoding UTF8
Write-Host "[OK] Multi-language AGENTS.md configured!" -ForegroundColor Green

# 4. Skill: strata-turbo
@"
---
name: strata-turbo
description: Optimizes reasoning speed, context efficiency, and multi-language clarity for local and cloud agents.
---

# High-Speed Execution Rules
1. **Language:** Always match the user's prompt language naturally.
2. **Zero Fluff:** Skip long intros and outros; deliver direct solutions.
3. **Surgical Diffs:** Show only changed lines with minimal context instead of rewriting entire files.
4. **Lean Context:** Read specific functions/sections to keep KV cache light and fast.
"@ | Set-Content -Path "$skillsDir\strata-turbo\SKILL.md" -Encoding UTF8

# 5. Skill: meupilot (Bilingual 1-word commands)
@"
---
name: meupilot
description: 1-word system triggers: status (RAM/processes/port 8080), clean/limpar (close heavy background apps & flush DNS), pin-cloud/fixar-nuvem (set OpenRouter Free), pin-local/fixar-local (set Strata Local)
---

# MeuPilot - Windows Productivity Automation

### status
Run silent PowerShell checking free/total RAM, active processes (strata, opencode, chrome, msedge), port 8080 status, and default model in opencode.json. Reply in max 5 lines in the user's language.

### clean / limpar
Close browsers and heavy background apps (keeping Terminal, OpenCode, Strata, and GPU drivers untouched), flush DNS (`ipconfig /flushdns`), and report freed RAM in GB.

### pin-cloud / fixar-nuvem
Update `"model"` in `"$env:USERPROFILE\.config\opencode\opencode.json"` to `"openrouter/nvidia/nemotron-3-ultra-253b-a12b:free"` and confirm in 1 line.

### pin-local / fixar-local
Update `"model"` in `"$env:USERPROFILE\.config\opencode\opencode.json"` to `"strata/qwen3.8-flash-next-coder-iq1_m"` and confirm in 1 line.
"@ | Set-Content -Path "$skillsDir\meupilot\SKILL.md" -Encoding UTF8
Write-Host "[OK] Skills 'strata-turbo' and 'meupilot' installed!" -ForegroundColor Green

# 6. Create 3 Desktop shortcuts (supports standard & OneDrive Desktop)
$desktops = @(
    [Environment]::GetFolderPath("Desktop"),
    "$env:USERPROFILE\Desktop",
    "$env:USERPROFILE\OneDrive\Desktop",
    "$env:USERPROFILE\OneDrive\Área de Trabalho"
) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -Unique
foreach ($desk in $desktops) {
    if ($lang -eq "2") {
        $nCloud = "Iniciar-IA-Nuvem.bat"
        $nLocal = "Iniciar-IA-Local.bat"
        $nFree  = "Encerrar-IA-Liberar-PC.bat"
    } else {
        $nCloud = "Start-AI-Cloud.bat"
        $nLocal = "Start-AI-Local.bat"
        $nFree  = "Stop-AI-Free-RAM.bat"
    }

    @"
@echo off
title OpenCode - Cloud Mode (Fast & Lightweight)
cd /d "%USERPROFILE%"
start "OpenCode Cloud" powershell.exe -NoExit -Command "opencode"
"@ | Set-Content -Path (Join-Path $desk $nCloud) -Encoding ASCII

    @"
@echo off
title Starting Strata + OpenCode (Local Mode)
powershell -NoProfile -Command "$apps = @('chrome','msedge','brave','opera','firefox','Discord','Spotify','steam','EpicGamesLauncher','Teams','OneDrive'); foreach ($a in $apps) { Get-Process -Name $a -ErrorAction SilentlyContinue | Stop-Process -Force }; ipconfig /flushdns | Out-Null; [System.GC]::Collect()"
start "Strata Server" powershell.exe -NoExit -Command "strata launch"
timeout /t 5 /nobreak >nul
cd /d "%USERPROFILE%"
start "OpenCode Local" powershell.exe -NoExit -Command "opencode"
"@ | Set-Content -Path (Join-Path $desk $nLocal) -Encoding ASCII

    @"
@echo off
title Stopping Local AI & Reclaiming RAM/VRAM
powershell -NoProfile -Command "Get-Process | Where-Object { `$_.ProcessName -match 'strata|opencode|bun|node|llama' } | Stop-Process -Force -ErrorAction SilentlyContinue"
ipconfig /flushdns | Out-Null
powershell -NoProfile -Command "[System.GC]::Collect(); [System.GC]::WaitForPendingFinalizers()"
taskkill /f /im explorer.exe >nul 2>&1
start explorer.exe
exit
"@ | Set-Content -Path (Join-Path $desk $nFree) -Encoding ASCII

    Write-Host "[OK] Shortcuts created in: $desk" -ForegroundColor Green
}

Write-Host "`nDone! Launch your Cloud shortcut and run '/connect' to link your free OpenRouter API key." -ForegroundColor Cyan