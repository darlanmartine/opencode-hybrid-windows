<div align="right"><b>🌐 Language:</b> 🇺🇸 English | <a href="README.pt-BR.md">🇧🇷 Português</a> | <a href="https://github.com">🇪🇸 Español</a> | <a href="https://github.com">🇫🇷 Français</a> | <a href="https://github.com">🇩🇪 Deutsch</a> | <a href="https://github.com">🇨🇳 中文</a> | <a href="https://github.com">🇯🇵 日本語</a></div>

# 🚀 OpenCode + Strata Hybrid (Windows Productivity Kit)

> **An open-source Windows toolkit to run terminal AI coding agents by seamlessly switching between ultra-fast Free Cloud APIs (1.4s) and Local 125B LLMs — with 1-click RAM/VRAM reclamation and automatic multi-language support.**

![License MIT](https://shields.io/badge/license-MIT-blue.svg)
![Platform Windows](https://shields.io/badge/platform-Windows-0078D6.svg)
![Multi-Language](https://shields.io/badge/languages-8%20supported-success.svg)

## 📐 Architecture Diagram

```mermaid
`mermaid
flowchart LR
`
    User["User"] --> OpenCode["OpenCode Agent<br/>(Contexto Enxuto: 602 tokens)"]
    OpenCode --> FastTasks["Fast Tasks (1.4s)"] --> Cloud["Cloud Architect<br/>(Gemini / OpenRouter Free)"]
    OpenCode --> HeavyTasks["Heavy / Offline Tasks"] --> Worker["Hybrid Worker<br/>(delegar_local.py)"] --> Strata["Niko1221/Strata 125B<br/>(Port 8080)"]
    Strata -.->|Auto-Fallback (0.4s)| Cloud
    GUI["Windows GUI Cockpit<br/>(painel_hibrido.py)"] --> Clean["1-Click RAM/VRAM Cleanup<br/>(~19.5 GB freed)"]
```

---

<p align="center">
  <img src="assets/painel_preview.png" alt="OpenCode + Strata Hybrid Cockpit Live Demo" width="100%"/>
  <br/>
  <b>🔥 Live Demo: Freeing 19.5 GB of RAM (99% ➔ 18% in 2s) & Switching to 1.4s Cloud Mode</b>
</p>

---

## 💡 Why a Hybrid AI Architecture?

Running terminal AI agents like **OpenCode** on Windows usually forces a painful trade-off:
* **Cloud-Only:** Fast, but vulnerable to strict free-tier rate limits or high costs on large codebases.
* **Local-Only:** Large models like `Qwen 3.8 Coder 125B` (via **Strata**) offer total privacy and unlimited usage, but consume ~23 GB of RAM and ~11 GB of VRAM, requiring manual cleanup before running heavy workloads, rendering, or games.

This project bridges both worlds with **3 one-click Desktop shortcuts**, **-96% prompt context optimization**, **dynamic language matching**, and **1-word automation triggers**.

---

## 📊 Real-World Performance & Hardware Benchmarks

Tested on Windows (24 GB DDR4 RAM, 12 GB VRAM GPU, NVMe SSD):

![Performance Benchmark](assets/performance_benchmark.png)

![Hardware Footprint](assets/hardware_footprint.png)

---

## ⚡ The 3 One-Click Operating Modes

The installer automatically creates three `.bat` launchers on your Desktop (compatible with standard or **OneDrive** Desktops):

| Desktop Shortcut | Best Used For | Hardware Footprint | Average Speed |
| :--- | :--- | :--- | :--- |
| **`Start-AI-Cloud.bat`** | **80% of daily work:** rapid coding, scripts, and debugging without closing browser tabs or apps. | **~0.7 GB RAM** / GPU idle | **1.4s – 5s** (OpenRouter Free) |
| **`Start-AI-Local.bat`** | **20% heavy / offline tasks:** large files, full privacy, and zero daily token limits. | **~23.6 GB RAM** / **10.8 GB VRAM** | **8 – 14 tok/s** (Strata 125B) |
| **`Stop-AI-Free-RAM.bat`** | **End of session / Heavy apps:** kills hidden local LLM processes, flushes DNS, and restores Explorer. | Reclaims **~19.5 GB RAM** | Instant (~2 seconds) |

---

## 🗣️ 1-Word Automation Triggers (`meupilot` Skill)

Type a single word inside OpenCode to manage your system without writing prompts (works in English and Portuguese):

* **`status`** — Checks free/total RAM, active processes, port `8080` status, and active default model.
* **`clean`** / **`limpar`** — Closes heavy background browsers/apps (keeping terminal & GPU drivers safe) and flushes DNS.
* **`pin-cloud`** / **`fixar-nuvem`** — Sets `OpenRouter Free` as the default startup model in `opencode.json`.
* **`pin-local`** / **`fixar-local`** — Sets `Strata Local 125B` as the default startup model in `opencode.json`.

---

## 🛠️ Quick Installation (2 Minutes)

1. Install **[OpenCode](https://opencode.ai)** on Windows *(and optionally **[Strata](https://github.com)** for local 125B inference)*.
2. Get a free API key from **[OpenRouter](https://openrouter.ai)** (`sk-or-...`).
3. Clone or download this repository, open **PowerShell** inside the folder, and run:
   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\install.ps1
   ```
4. Choose your shortcut language: **1 = English** | **2 = Português PT-BR**.
5. Use the **Cloud shortcut** for daily work. Run `/connect` once to paste your OpenRouter key.

---

## 🖥️ Visual Hybrid Panel (`painel_hibrido.py`)

A modern **Dark Mode (#0d1117)** graphical control panel built with pure **tkinter** (zero external dependencies):

* Live Windows RAM gauge (total / used / free) refreshing every **2 seconds**.
* 3 large one-click buttons mirroring the Desktop shortcuts:
  * **⚡ Modo NuvCloud (OpenRouter Free)** — opens OpenCode in your user folder without closing anything.
  * **🧠 Modo Local 125B (Strata)** — quietly closes heavy browsers, then launches the Strata server + OpenCode.
  * **🧹 Liberar Memory & Encerrar IA** — kills local `strata / opencode / node-llama` processes and reclaims RAM.
* Fully bilingual interface (Portuguese / English).

```powershell
python painel_hibrido.py
```

---

## 📁 Repository Structure

```
opencode-strata-hybrid/
├── install.ps1              # Universal bilingual installer
├── painel_hibrido.py        # Dark-mode tkinter visual panel (live RAM + 3 modes)
├── generate_charts.py       # Generates global benchmark charts
├── assets/                  # Chart images (auto-generated)
├── .gitignore
├── LICENSE                  # MIT License
├── README.md                # This file (English default)
└── README.pt-BR.md          # Portuguese (Brazil) version
```

---

## 🔧 Manual Configuration (Optional)

If you prefer manual setup, the installer does the following:

**`$env:USERPROFILE\.config\opencode\opencode.json`** — Hybrid provider config:
```json
{
  "$schema": "https://opencode.ai",
  "provider": {
    "strata": {
      "npm": "@ai-sdk/openai-compatible",
      "name": "Strata Local",
      "options": {
        "baseURL": "http://127.0.0.1:8080/v1",
        "apiKey": "strata"
      },
      "models": {
        "qwen3.8-flash-next-coder-iq1_m": {
          "name": "Qwen 3.8 Coder IQ1_M (Local)",
          "limit": { "context": 32768, "output": 4096 },
          "options": { "reasoningEffort": "low" }
        }
      }
    }
  },
  "model": "openrouter/nvidia/nemotron-3-ultra-253b-a12b:free"
}
```

**Skills installed to `$env:USERPROFILE\.config\opencode\skills\`:**
- `strata-turbo` — Speed & context optimization
- `meupilot` — 1-word triggers (status, clean/limpar, pin-cloud/fixar-nuvem, pin-local/fixar-local)

---

## 🌍 Multi-Language Support

The installer detects your Windows UI language preference and creates shortcuts accordingly. The `meupilot` skill **dynamically matches** the language of your prompt — reply in English, Portuguese, Spanish, or any language you use.

---

## 📜 License

**MIT License** — Free for personal and commercial use. See [LICENSE](LICENSE).

---


---

## 💻 Runs on Any Windows PC (3 Hardware Profiles)

<p align="center"><img src="assets/hardware_tiers.png" alt="3 Hardware Profiles Matrix" width="100%"></p>

Because initial prompt overhead is trimmed by **-96% (602 tokens)**, you don't need an expensive workstation to use this kit:

| Hardware Tier | Specs | Recommended Setup | Memory Footprint |
| :--- | :--- | :--- | :--- |
| **🟢 Tier 1: Basic / Office Laptop** | **4 GB – 8 GB RAM** (Integrated GPU / Old CPU) | **100% Cloud Mode** (Google Gemini 3.5 Flash Lite / OpenRouter Free) | **~0.7 GB RAM** / 0% GPU |
| **🟡 Tier 2: Mid-Range PC** | **16 GB RAM** + **6 GB – 8 GB VRAM** (GTX 1660 / RTX 3060 / RX 6600) | **Hybrid Cloud + Ollama** (qwen2.5-coder:7b / qwen3:8b) | **~6.5 GB RAM** / **~5.5 GB VRAM** |
| **🟣 Tier 3: Workstation / Gaming** | **24 GB – 32 GB+ RAM** + **12 GB+ VRAM** (RX 6750 XT / RTX 4070+) | **Hybrid Cloud + [Niko1221/Strata](https://github.com) 125B** + 1-Click RAM Cleanup | **~23.6 GB RAM** / **~10.8 GB VRAM** |

## 🤝 Contributing

PRs welcome for:
- Additional language localizations
- New benchmark scenarios
- Improved process cleanup logic
- ARM64 / Linux compatibility layers

---

## ⭐ Star History

If this saves you time, consider starring the repo — it helps others discover the hybrid approach!



