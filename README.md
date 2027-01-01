# ? Strata Sovereign v2.0 ? Sub-6ms Deterministic AI Security & Neuro-Symbolic OS

[![Proof Gate](https://github.com/darlanmartine/opencode-hybrid-windows/actions/workflows/strata_proof_gate.yml/badge.svg)](https://github.com/darlanmartine/opencode-hybrid-windows/actions/workflows/strata_proof_gate.yml) [![Sovereign v2.0 CI](https://github.com/darlanmartine/opencode-hybrid-windows/actions/workflows/strata_sovereign_ci.yml/badge.svg)](https://github.com/darlanmartine/opencode-hybrid-windows/actions/workflows/strata_sovereign_ci.yml) [![Whitepaper](https://img.shields.io/badge/Whitepaper-Sub--6ms_AI_Security-7C3AED)](./STRATA_V2_WHITEPAPER.md)

> **New in `v2.0.0-sovereign`:** Local-first **MCP JSON-RPC Firewall (`0.67?5.63 ms`)**, runtime **Zero-Egress TCP Socket Trap (`2.91 ms`)**, **Agent Witness Notary (`3.33 ms`)**, and **Best-of-N Sandbox Code Reasoner (`3/3 ? 100%`)** with hardware-backed **Ed25519 + SHA-256 Merkle proofs**. Read the full [Technical Whitepaper & Benchmarks](./STRATA_V2_WHITEPAPER.md).

> **1-Click MCP Firewall Setup (`v2.1`):** Run `strata-v2 install-mcp --client all` to auto-configure **Claude Desktop**, **Cursor**, and **OpenCode** with automatic backups.


![Market Latency Comparison](./assets/market_latency_comparison.png)
![Adversarial Defense Benchmark](./assets/adversarial_v2_benchmark.png)
![Apex Reasoner Benchmark](./assets/apex_v2_benchmark.png)

---
# ⚡ Strata Neuro-Symbolic Hybrid OS (v6.3 / v1.0 Global)

**Ultra-Low Latency Local-First & Zero-Trust AI Gateway for Windows** — Combines native GPU inference (**2.28s** AST-verified Python code / **4.8s–6.0s** nested GBNF JSON on consumer 12GB GPUs), **1.91 ms** prefix/LRU cache bursts, **8/8 concurrent GPU requests in 5.1s**, deterministic **0.1 ms LGPD/PII redaction** before network routing, and **HMAC-SHA256** cryptographic audit logging.

![Cockpit Live Demo](https://raw.githubusercontent.com/install.ps1/assets/cockpit_demo.gif)

---

## 🚀 10-Second Zero-Friction Install (Any PC or Workstation)

Copy and paste **one single line** into PowerShell. Strata automatically detects your GPU/CPU tier, downloads the optimal GGUF model (`7B` for 12GB+ VRAM workstations or ultra-fast `1.5B` for mid-range laptops), starts the Zero-Trust Gateway, and opens the Live Cockpit:

```powershell
irm https://raw.githubusercontent.com/install.ps1/install.ps1 | iex
```

* **Portable `.exe` (No Python Required):** Download `StrataHybrid-Windows-x64.exe` directly from the [GitHub Releases](https://github.com/darlanmartine/opencode-hybrid-windows/releases) tab.
* **Plug Into Any AI Tool:** Point **OpenCode**, **Cursor**, **Cline**, **Continue**, or **n8n** to:
  * **Base URL:** `http://127.0.0.1:4000/v1`
  * **API Key:** `sk-strata-local`

---

## 📊 Verified Production Benchmarks (RX 6750 XT 12GB Vulkan)

Reproducible anytime on your own hardware via `python -m tests.e2e_production_suite`:

| Validation Stage | Measured Latency | Verification & Result |
| :--- | :---: | :--- |
| **1. Symbolic Guardrail (`rm -rf` / `.env`)** | **`839 ms` (`HTTP 403`)** | Blocked deterministically before touching GPU or Network |
| **2. LGPD PII Shield + `HMAC-SHA256` Ledger** | **`0.1 ms`** | Redacts CPF/CNPJ/API keys + signs tamper-evident audit receipts |
| **3. Nested Strict JSON (`GBNF`)** | **`4.8s – 6.0s`** | 100% schema-valid nested corporate contract extraction |
| **4. Production Python Code (`ast.parse`)** | **`2.28s`** | Clean code verified via `ast.parse()` before delivery |
| **5. 10x Cache Burst Throughput** | **`1.91 ms / req`** | Sub-2ms warm prefix/LRU memory cache hits |
| **6. 8x Concurrent GPU Stress Test** | **`5.10s` (`8/8 OK`)** | Zero drops under simultaneous multi-thread Vulkan load |

![AegisFlow Benchmark Charts](https://raw.githubusercontent.com/install.ps1/projects/aegisflow_benchmark/benchmark_charts.png)

---

## 🧩 Built-In Production Modules & Showcase Projects

* **🛡️ `projects/strata_sentinel/` (Strata Sentinel v2.0):** Autonomous AppSec scanner with static secret pre-check, GPU deep audit, `ast.parse()` auto-patching, SQLite scan history, and `HMAC-SHA256` receipts.
* **💼 `projects/aegisflow_benchmark/` (Strata AegisFlow):** FinOps & LGPD compliance pipeline extracting real contracts via GBNF JSON with `0.1 ms` PII redaction.
* **📄 `src/doc_vault.py` (Strata DocVault):** Offline Zero-Trust PDF auditor with PII masking and cryptographic receipts.
* **⚙️ `src/hardware_scaler.py` & `src/auto_bootstrap.py`:** 3-Tier adaptive hardware runtime for mid-range laptops, 12GB–24GB workstations, and multi-GPU servers.

---

## ☕ Support & Contact

* **Brazil (Pix):** `f78e8393-3aa6-44e1-a6a8-800b90468755`
* **Contact / AI Engineering & Automation:** `darlanmartine@gmail.com`

## 📜 License

**MIT License** — Free for personal and commercial use.

## Cryptographic Proof-of-Compliance (STRATA-POC-V1)
[![Strata Proof Gate](https://github.com/darlanmartine/opencode-hybrid-windows/actions/workflows/strata_proof_gate.yml/badge.svg)](https://github.com/darlanmartine/opencode-hybrid-windows/actions/workflows/strata_proof_gate.yml)
- **Ed25519 + SHA-256 Merkle Chain + Windows DPAPI:** Tamper-evident offline compliance proofs via `python strata_certify.py certify`.
