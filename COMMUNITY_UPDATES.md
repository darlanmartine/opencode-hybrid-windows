# Community Integration Updates (v5.1.0)

## 1. OpenCode Integration Update
### Native Windows Neuro-Symbolic Hybrid Gateway (`v5.1.0`)
We shipped **v5.1.0** of **OpenCode + Strata Hybrid Cockpit** — an open-source (MIT) Windows gateway connecting OpenCode to local engines (`Strata 8080` / `Ollama 11434`) and cloud APIs (`DeepSeek Direct` / `OpenRouter`) via `http://localhost:4000/v1`:
- **Split Inference ("Draft & Pass"):** Fast local models (`1B-4B` or `125B` quantized with `120-token` short-draft cap) handle deterministic math, PII masking, and quick drafts while cloud models handle heavy code generation.
- **Deterministic Guardrails:** Pre-execution AST math solver + post-execution Python `ast.parse` validator (`VALIDATED_AST_OK`).
- **Real Windows Benchmark:** ~1,150 ms (Direct Cloud + AST) | **1.4 ms** (Warm Local LRU Cache Hit).
- **Repository:** https://github.com

## 2. Strata Community Showcase
### Hybrid "Draft & Pass" Companion for Strata on Windows (`v5.1.0`)
**OpenCode + Strata Hybrid Cockpit v5.1.0** pairs Strata's local GGUF server (`localhost:8080`) with cloud APIs without freezing consumer RAM/VRAM:
- Auto-detects local `.gguf` files and exposes a 1-click System Tray switcher (`Ctrl+Alt+H`) between **Fast Micro-AI (1B-4B)** and **Compressed 125B (120-token short-draft)**.
- Masks PII locally and validates math/Python code deterministically before output.
- **Repository:** https://github.com
