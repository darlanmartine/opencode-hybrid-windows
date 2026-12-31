---
name: hybrid-worker
description: Hierarchical Multi-Agent Orchestrator v2.3 (Cloud Architect + Local 125B Worker) with Live Telemetry Badges, Privacy Shield, and 0.4s auto-fallback.
---

# Hybrid Worker v2.3 — Orquestracao Hierarquica com Telemetria & Escudo de Privacidade

1. **Delegacao Automatica para o Local 125B:** Para codigo extenso, arquivos > 15 KB ou palavras sensiveis (`senha`, `contrato`, `cpf`, `cnpj`, `confidencial`, `.env`, `balanco`), execute:
   `python "$env:USERPROFILE\.config\opencode\skills\hybrid-worker\delegar_local.py" "Instrucao" "caminho_opcional"`
2. **Telemetria:** Preserve e mostre na primeira linha da resposta o selo `[ROUTE: ...]` retornado pelo script.
3. **Escudo de Privacidade:** Se retornar `[ROUTE: PRIVACY SHIELD BLOCKED ...]`, nunca envie o arquivo para a nuvem; avise o usuario para ativar o Modo Local 125B no Cockpit.