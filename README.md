<div align="right"><b>🌐 Language:</b> 🇺🇸 English | <a href="README.pt-BR.md">🇧🇷 Português</a></div>

<p align="center"><img src="assets/hero_banner.png" alt="Hero Banner" width="100%"></p>

<p align="center"><a href="https://github.com/darlanmartine/opencode-hybrid-windows/releases/latest"><img src="https://img.shields.io/badge/Download_Cockpit-v2.2.0_(.EXE)-2ea44f?style=for-the-badge" alt="Download v2.2.0"></a></p>

## 🔥 Highlights & Visual Cockpit

* **770x Faster Latency:** Drops response time from **18 min** to **1.4s** in Hybrid Cloud mode.
* **-96% Context Overhead:** Trims startup skill bloat from **15,826** down to **602 tokens**.
* **Multi-Agent Orchestration:** Cloud AI delegates heavy/private tasks to Local 125B with **0.4s auto-fallback**.
* **1-Click RAM Cleanup:** Reclaims **~19.5 GB RAM** in 2 seconds before gaming or heavy workloads.

<p align="center"><img src="assets/painel_preview.png" alt="Cockpit UI" width="720"></p>

## 📊 Benchmarks & Memory Footprint

<p align="center"><img src="assets/performance_benchmark.png" alt="Benchmarks" width="100%"></p>
<p align="center"><img src="assets/hardware_footprint.png" alt="Footprint" width="100%"></p>

## 💻 Runs on Any Windows PC (3 Hardware Profiles)

<p align="center"><img src="assets/hardware_tiers.png" alt="Hardware Tiers" width="100%"></p>


## 🌐 Universal Hybrid Proxy (proxy_hibrido.py — Works With Any AI App)

Run **Iniciar-Proxy-Universal.bat** (or python proxy_hibrido.py) to expose a local OpenAI-compatible gateway at **127.0.0.1:4000/v1** for **OpenCode, Cline, Roo Code, Continue.dev**, or custom scripts:
* **Privacy & Large-File Lock:** Automatically routes prompts >15 KB or containing sensitive terms (password, secret, cpf, contract, .env) strictly to Local 125B (Port 8080) or Ollama (Port 11434).
* **0.4s Cloud-to-Local Failover:** Uses fast Free Cloud APIs (1.4s) by default and switches seamlessly to local inference if internet drops or rate limits hit.

## 🛠 Quick Installation

1. Download **OpenCode-Hybrid-Cockpit.exe** from [Releases v2.2.0](https://github.com/darlanmartine/opencode-hybrid-windows/releases/latest) or run `.\install.ps1` in PowerShell.
2. Connect your free key via `/connect` inside OpenCode and use 1-word triggers (`status`, `doctor`, `clean`, `offline`).

## 📜 License

**MIT License** — Free for personal and commercial use. See [LICENSE](LICENSE).
