# Deterministic Sub-6ms AI Security at the Edge: An Open-Source Contribution & Collaboration Proposal

**Author:** Darlan Martins Morais (AI Systems Engineer — Brazil)  
**Repository:** [darlanmartine/opencode-hybrid-windows](https://github.com/darlanmartine/opencode-hybrid-windows)  
**Release & Benchmarks:** [v2.0.0-sovereign](https://github.com/darlanmartine/opencode-hybrid-windows/releases/tag/v2.0.0-sovereign)  

---

## A Note of Respect to the Teams Pioneering AI Infrastructure

First, a sincere note of respect to the engineering teams at **NVIDIA (NeMo Guardrails)**, **Meta (Llama Guard)**, **Protect AI (LLM Guard)**, **Portkey**, **Lakera**, and the **Model Context Protocol (MCP)** community. Your work established the standards that make enterprise AI deployment possible today.

Any reference to your public benchmarks in this work is made strictly out of admiration—as an independent systems engineer looking to contribute a complementary deterministic layer and earn the opportunity to build large-scale AI infrastructure alongside world-class engineering teams.

---

## 1. Executive Summary: The Local-First Sovereign Edge

While neural classifiers and cloud AI gateways excel at semantic intent detection, enterprise adoption of autonomous coding agents and MCP tools still encounters three structural bottlenecks at the host boundary:

1. **Multi-Turn Latency (`100 ms – 1,200 ms`):** Adding extra neural LLM judge turns per tool call compounds latency and remains susceptible to probabilistic prompt injections.
2. **Data Sovereignty & Regulatory Compliance (LGPD / GDPR / HIPAA):** Routing sensitive legal, medical, or financial payloads to external proxies exposes raw PII before redaction occurs.
3. **Cryptographic Non-Repudiation:** Standard JSON logs can be altered post-execution; Data Protection Officers (DPOs) and auditors cannot verify offline whether a guardrail actually enforced policy or whether host sockets leaked data.

**Strata Sovereign v2.0** addresses these three gaps directly on consumer workstation hardware (**AMD Ryzen 5 5500X3D + Radeon RX 6750 XT 12GB Vulkan**). By pairing **deterministic symbolic enforcement** (`ast.parse()` + runtime TCP socket trapping) with **hardware-backed Ed25519 + SHA-256 Merkle proofs** (custodied via Windows DPAPI), Strata enforces mathematical security invariants in **2.91 ms – 5.63 ms**—designed to operate *in front of* and *alongside* neural guardrails.

---

## 2. Reproducible Engineering Methodology

Rather than trusting a single probabilistic LLM generation, **Strata Sovereign v2.0** orchestrates four deterministic layers in sequence, tested against adversarial vectors and sealed with offline-verifiable cryptographic receipts:

* **Strata Apex Reasoner (`strata-v2 apex`):** Executes parallel **Best-of-N** candidate sampling across concurrent GPU slots (`ThreadPoolExecutor`), validates syntax and security invariants via `ast.parse()`, runs real unit-test assertions inside an isolated subprocess sandbox, and triggers traceback-guided self-repair (**3/3 — 100.0% deterministic pass rate**, dropping to **42.97 ms** on warm semantic cache).
* **Zero-Trust MCP Firewall (`strata-v2 mcp-guard`):** Wraps `stdio` JSON-RPC 2.0 MCP servers bidirectionally, blocking tool poisoning, shell/credential exfiltration, and PII leaks in **0.67 ms – 5.63 ms** before payloads reach the host or the agent.
* **Sovereign Air-Gap Vault (`strata-v2 airgap-vault`):** Hooks `socket.socket.connect` at runtime to refuse any non-loopback TCP egress (`ConnectionRefusedError`), sealing an Ed25519 receipt proving `ZERO_EGRESS_VERIFIED_0_BYTES` in **2.91 ms**.
* **Agent Witness Notary (`strata-v2 witness`):** Mints time-bound HMAC-SHA256 + Ed25519 action passports (`TTL`) prior to high-impact operations, neutralizing Indirect Prompt Injection and replay attacks in **3.33 ms**.

![Strata Sovereign v2.0 vs Industry Platforms](./assets/market_latency_comparison.png)

---

## 3. Complementary Benchmark Overview (Local Edge vs. Industry Standards)

| Solution / Framework | Inspection Latency | Primary Strength / Architecture | Offline Cryptographic Proof (`Ed25519` + `Merkle`) | Native MCP + Zero-Egress Socket Lock |
| :--- | :--- | :--- | :--- | :--- |
| **Strata Sovereign v2.0 (This Work)** | **2.91 ms – 5.63 ms** | Deterministic Symbolic + AST + Socket Trap | **Yes (Windows DPAPI Hardware + Web Crypto)** | **Yes (`0.67 ms – 5.63 ms` \| 8/8 Blocked)** |
| **NVIDIA NeMo Guardrails** | ~250 ms – 1,200 ms | Programmable Dialog Rails & Neural Judge | No (Standard text logs) | Complementary (Dialog layer) |
| **Meta Llama Guard 3 (8B)** | ~80 ms – 350 ms (GPU) | Deep Semantic Safety Classification | No | Complementary (Semantic layer) |
| **LLM Guard (Protect AI)** | ~40 ms – 180 ms (CPU/ONNX) | Local NER & ONNX Prompt/Output Scanners | No | Complementary (NER/ONNX layer) |
| **Cloud AI Gateways (Lakera / Portkey)** | ~50 ms – 200 ms + WAN | Managed Enterprise Routing & Observability | No (Cloud custody) | Complementary (Cloud edge) |

![Strata Sovereign v2.0 Adversarial Defense Benchmark](./assets/adversarial_v2_benchmark.png)
![Strata Apex Reasoner Benchmark](./assets/apex_v2_benchmark.png)

---

## 4. Open-Source Artifacts & Direct Contact

All source code, benchmark suites, and offline verification tools are open-source and reproducible without external cloud dependencies:

* **Full Technical Whitepaper:** [STRATA_V2_WHITEPAPER.md](https://github.com/darlanmartine/opencode-hybrid-windows/blob/main/STRATA_V2_WHITEPAPER.md)
* **Market Latency Comparison Chart:** [market_latency_comparison.png](https://github.com/darlanmartine/opencode-hybrid-windows/blob/main/assets/market_latency_comparison.png)
* **Adversarial Defense Benchmark (`8/8 Blocked`):** [adversarial_v2_benchmark.png](https://github.com/darlanmartine/opencode-hybrid-windows/blob/main/assets/adversarial_v2_benchmark.png)
* **Apex Reasoner Benchmark (`3/3 Verified`):** [apex_v2_benchmark.png](https://github.com/darlanmartine/opencode-hybrid-windows/blob/main/assets/apex_v2_benchmark.png)
* **Direct Contact (Engineering & Collaboration):** `darlanmartine@gmail.com` | [GitHub Profile](https://github.com/darlanmartine)

I built this architecture independently from Brazil with a clear goal: **to contribute meaningful, verifiable engineering to the global AI infrastructure ecosystem and collaborate on large-scale systems alongside the teams shaping the future of safe, autonomous AI.**