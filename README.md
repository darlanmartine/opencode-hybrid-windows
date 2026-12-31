# ⚡ OpenCode + Strata Hybrid Cockpit (`v5.1.0`)

**Neuro-Symbolic Split Inference Engine for Windows** — Combines fast local models (`1B–4B` or compressed `125B` short-draft mode) for deterministic **Math/AST validation**, **PII privacy masking**, and **11 ms local LRU caching** with high-speed cloud APIs (`DeepSeek Direct` & `OpenRouter`), 1-click OpenCode setup, and System Tray control.

![Hero Banner](assets/hero_banner.png)

## 🎬 Live Split-Inference & Cache Demo (11 ms Peak)

![Cockpit Live Demo](assets/cockpit_demo.gif)

## 🏆 Real-World Benchmark vs. Other Platforms (`v5.1.0`)

Measured live on Windows 11 and reproducible by anyone running `python benchmark.py`:

| Platform / Architecture | Repeated / Context Latency | Math & Python Code Accuracy | Token & Cost Efficiency | Privacy (PII) & Windows UX |
| :--- | :--- | :--- | :--- | :--- |
| **OpenCode + Strata Hybrid Cockpit (`v5.1.0`)** | **`11 – 12 ms`** *(Warm LRU Cache)*<br>`3,652 ms` *(Cold Cloud + AST)* | **Dual Neuro-Symbolic Layer** *(Pre-exec AST math + Post-exec `ast.parse` verified)* | **`-97%` startup bloat** + history compression (`+41,940` tokens saved/session) | **Local PII Masking** + Native `.exe` & System Tray (`Ctrl+Alt+H`) |
| **Standard OpenCode / Cline** *(Raw Cloud API)* | `2,500 – 5,000 ms` *(Resends full context every turn)* | **Probabilistic only** *(No deterministic syntax/math guardrails)* | Sends full unfiltered history (burns quotas fast) | Sends raw files/PII directly to cloud; CLI/JSON setup |
| **100% Local LLM (`30B–125B` Solo)** *(Ollama / LM Studio)* | `5,000 – 25,000+ ms` *(CPU/GPU bottleneck)* | **Probabilistic only** *(Smaller local models hallucinate more)* | $0 API cost, but requires **16 GB – 64 GB RAM/VRAM** | 100% offline, but freezes consumer laptops |
| **Generic Gateways** *(LiteLLM / Raw Routers)* | `1,500 – 3,500 ms` *(No local semantic/LRU cache)* | **None** *(Pass-through proxy only)* | Full token billing without context pruning | Requires Docker/YAML/CLI; no local PII filter |

![Performance Benchmark](assets/performance_benchmark.png)

## 🖥️ Visual Cockpit & Live Telemetry

![Cockpit UI](assets/painel_preview.png)

### Key Engineering Differentiators
- **Split Inference ("Draft & Pass"):** Switch with 1 click between **Fast Micro-AI (`1B–4B`)** and **Compressed `125B` (`120-token` short-draft cap)** so large local models never freeze your PC.
- **Deterministic Guardrails (`VALIDATED_AST_OK`):** Evaluates mathematical expressions via safe AST before inference and validates every returned Python code block via `ast.parse` before delivery.
- **Multi-Provider Resilience + Auto-Heal:** Native support for **DeepSeek Direct**, **OpenRouter dynamic `:free` auto-discovery**, and **0.15s local failover** to Strata (`8080`) or Ollama (`11434`).
- **Reproducible Benchmark Included:** Run `python benchmark.py` anytime to verify latency and `/stats` telemetry on your own hardware.

## 🚀 Quick Start (Windows)
1. Download **`OpenCode-Hybrid-Cockpit.exe`** from [Releases](../../releases) or clone this repository and run `python painel_hibrido.py`.
2. Click **`🔑 Chave API Rede`** to save your DeepSeek or OpenRouter key, then click **`⚡ Modo Neuro-Simbólico`** to launch OpenCode pre-configured at `http://localhost:4000/v1`.

## ☕ Support & Contact
- **Brazil (Pix):** `f78e8393-3aa6-44e1-a6a8-800b90468755`
- **Global (Ko-fi):** https://ko-fi.com
- **Contact / Automation Services:** `darlanmartine@gmail.com`

## 📜 License
**MIT License** — Free for personal and commercial use.

