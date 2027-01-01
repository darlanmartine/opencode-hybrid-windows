# âš¡ Strata Neuro-Symbolic Hybrid OS (v6.3 / v1.0 Global)

**Ultra-Low Latency Local-First & Zero-Trust AI Gateway for Windows** â€” Combines native GPU inference (**2.28s** AST-verified Python code / **4.8sâ€“6.0s** nested GBNF JSON on consumer 12GB GPUs), **1.91 ms** prefix/LRU cache bursts, **8/8 concurrent GPU requests in 5.1s**, deterministic **0.1 ms LGPD/PII redaction** before network routing, and **HMAC-SHA256** cryptographic audit logging.

![Cockpit Live Demo](https://githubusercontent.com/assets/cockpit_demo.gif)

---

## ðŸš€ 10-Second Zero-Friction Install (Any PC or Workstation)

Copy and paste **one single line** into PowerShell. Strata automatically detects your GPU/CPU tier, downloads the optimal GGUF model (`7B` for 12GB+ VRAM workstations or ultra-fast `1.5B` for mid-range laptops), starts the Zero-Trust Gateway, and opens the Live Cockpit:

```powershell
irm https://githubusercontent.com/install.ps1 | iex
```

* **Portable `.exe` (No Python Required):** Download `StrataHybrid-Windows-x64.exe` directly from the [GitHub Releases](https://github.com/darlanmartine/opencode-hybrid-windows/releases) tab.
* **Plug Into Any AI Tool:** Point **OpenCode**, **Cursor**, **Cline**, **Continue**, or **n8n** to:
  * **Base URL:** `http://127.0.0.1:4000/v1`
  * **API Key:** `sk-strata-local`

---

## ðŸ“Š Verified Production Benchmarks (RX 6750 XT 12GB Vulkan)

Reproducible anytime on your own hardware via `python -m tests.e2e_production_suite`:

| Validation Stage | Measured Latency | Verification & Result |
| :--- | :---: | :--- |
| **1. Symbolic Guardrail (`rm -rf` / `.env`)** | **`839 ms` (`HTTP 403`)** | Blocked deterministically before touching GPU or Network |
| **2. LGPD PII Shield + `HMAC-SHA256` Ledger** | **`0.1 ms`** | Redacts CPF/CNPJ/API keys + signs tamper-evident audit receipts |
| **3. Nested Strict JSON (`GBNF`)** | **`4.8s â€“ 6.0s`** | 100% schema-valid nested corporate contract extraction |
| **4. Production Python Code (`ast.parse`)** | **`2.28s`** | Clean code verified via `ast.parse()` before delivery |
| **5. 10x Cache Burst Throughput** | **`1.91 ms / req`** | Sub-2ms warm prefix/LRU memory cache hits |
| **6. 8x Concurrent GPU Stress Test** | **`5.10s` (`8/8 OK`)** | Zero drops under simultaneous multi-thread Vulkan load |

![AegisFlow Benchmark Charts](https://githubusercontent.com/projects/aegisflow_benchmark/benchmark_charts.png)

---

## ðŸ§© Built-In Production Modules & Showcase Projects

* **ðŸ›¡ï¸ `projects/strata_sentinel/` (Strata Sentinel v2.0):** Autonomous AppSec scanner with static secret pre-check, GPU deep audit, `ast.parse()` auto-patching, SQLite scan history, and `HMAC-SHA256` receipts.
* **ðŸ’¼ `projects/aegisflow_benchmark/` (Strata AegisFlow):** FinOps & LGPD compliance pipeline extracting real contracts via GBNF JSON with `0.1 ms` PII redaction.
* **ðŸ“„ `src/doc_vault.py` (Strata DocVault):** Offline Zero-Trust PDF auditor with PII masking and cryptographic receipts.
* **âš™ï¸ `src/hardware_scaler.py` & `src/auto_bootstrap.py`:** 3-Tier adaptive hardware runtime for mid-range laptops, 12GBâ€“24GB workstations, and multi-GPU servers.

---

## â˜• Support & Contact

* **Brazil (Pix):** `f78e8393-3aa6-44e1-a6a8-800b90468755`
* **Contact / AI Engineering & Automation:** `darlanmartine@gmail.com`

## ðŸ“œ License

**MIT License** â€” Free for personal and commercial use.

## Cryptographic Proof-of-Compliance (STRATA-POC-V1)
[![Strata Proof Gate](https://github.com/darlanmartine/opencode-hybrid-windows/actions/workflows/strata_proof_gate.yml/badge.svg)](https://github.com/darlanmartine/opencode-hybrid-windows/actions/workflows/strata_proof_gate.yml)
- **Ed25519 + SHA-256 Merkle Chain + Windows DPAPI:** Tamper-evident offline compliance proofs via `python strata_certify.py certify`.
