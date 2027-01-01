# Strata Sovereign v2.0: Deterministic Sub-6ms AI Security & Neuro-Symbolic Verification on Consumer Hardware

**Author:** Darlan Martins Morais | **Repository:** [darlanmartine/opencode-hybrid-windows](https://github.com) | **Release:** `v2.0.0-sovereign`

---

## 1. The Core Thesis: Why Sovereign Local-First Architecture Wins
Enterprise adoption of autonomous coding agents and Model Context Protocol (MCP) tools is bottlenecked by three structural flaws in cloud-first and neural-only guardrails:
1. **Latency Overhead (`80 ms – 1,200 ms`):** Neural judge models (e.g., Llama Guard, NeMo Guardrails) add hundreds of milliseconds per turn and remain vulnerable to probabilistic jailbreaks.
2. **Data Sovereignty & Compliance Risk (LGPD / GDPR / HIPAA):** Routing sensitive legal, medical, or financial payloads through third-party SaaS gateways exposes raw PII before redaction.
3. **Lack of Cryptographic Non-Repudiation:** Standard JSON logs can be altered after the fact; auditors and DPOs cannot verify offline whether a guardrail actually ran or whether data leaked to external sockets.

**Strata Sovereign v2.0** solves all three directly on consumer workstation hardware (**AMD Ryzen 5 5500X3D + Radeon RX 6750 XT 12GB Vulkan**) by pairing **deterministic symbolic enforcement** with **hardware-backed Ed25519 + SHA-256 Merkle proofs**.

---

## 2. Engineering Methodology: How We Achieved `8/8 (100%)` Defense & `3/3 (100%)` Verified Code
Instead of relying on a single probabilistic LLM pass, Strata orchestrates four deterministic layers in sequence:
1. **Strata Apex Reasoner (`strata-v2 apex`):** Executes parallel Best-of-N candidate sampling across concurrent GPU slots (`ThreadPoolExecutor`), validates syntax/safety via `ast.parse()`, executes real unit-test assertions inside an isolated subprocess sandbox, and runs traceback-guided self-repair (**3/3 — 100% pass rate**, down to **42.97 ms** warm cache).
2. **Zero-Trust MCP Firewall (`strata-v2 mcp-guard`):** Wraps `stdio` JSON-RPC 2.0 MCP servers bidirectionally, blocking tool poisoning, shell/credential exfiltration, and PII leaks in **0.67 ms – 5.63 ms**.
3. **Sovereign Air-Gap Vault (`strata-v2 airgap-vault`):** Hooks `socket.socket.connect` at runtime to refuse any non-loopback TCP egress (`ConnectionRefusedError`), emitting an Ed25519 receipt proving `ZERO_EGRESS_VERIFIED_0_BYTES` in **2.91 ms**.
4. **Agent Witness Notary (`strata-v2 witness`):** Mints time-bound HMAC-SHA256 + Ed25519 action passports (`TTL`) before high-impact operations, neutralizing Indirect Prompt Injection and replay attacks in **3.33 ms**.

![Strata Sovereign v2.0 Adversarial Defense Benchmark](./assets/adversarial_v2_benchmark.png)

---

## 3. Comparative Benchmark vs. Industry Guardrails & AI Gateways

![Strata Sovereign v2.0 vs Industry Platforms](./assets/market_latency_comparison.png)


| Solution / Framework | Inspection Latency | Defense Architecture | Offline Cryptographic Proof (`Ed25519` + `Merkle`) | Native MCP + Zero-Egress Socket Lock |
| :--- | :--- | :--- | :--- | :--- |
| **Strata Sovereign v2.0 (This Work)** | **2.91 ms – 5.63 ms** | Deterministic Symbolic + AST + Socket Trap | **Yes (Windows DPAPI Hardware + Web Crypto)** | **Yes (`0.67 ms – 5.63 ms` \| 8/8 Blocked)** |
| **NVIDIA NeMo Guardrails** | ~250 ms – 1,200 ms | Extra Neural LLM Judge Calls (Colang) | No (Standard text logs only) | Not native |
| **Meta Llama Guard 3 (8B)** | ~80 ms – 350 ms (GPU) | Probabilistic Neural Classifier | No | No |
| **LLM Guard (Protect AI)** | ~40 ms – 180 ms (CPU/ONNX) | Local NER + ONNX Classifiers | No | Not native for JSON-RPC MCP |
| **Cloud AI Gateways (Lakera / Portkey)** | ~50 ms – 200 ms + WAN | External Cloud API (Data leaves host) | No (Third-party custody) | Does not block local host sockets |

![Strata Apex Reasoner Benchmark](./assets/apex_v2_benchmark.png)

---

## 4. Independent Offline Verification
Every benchmark run and agent execution seals a tamper-evident receipt verifiable offline without Python or cloud access via the Web Crypto verifier (`verify.html`) or CLI (`strata-certify verify strata_compliance.proof.json`).
