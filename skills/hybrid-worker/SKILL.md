---
name: hybrid-worker
description: Hierarchical AI Orchestration (Cloud Planner + Local 125B Worker). Automatically delegates heavy code generation, large file analysis, batch translations, or confidential offline tasks to local Strata 125B via delegar_local.py without burning cloud API quotas.
---

# Hybrid Worker — Orquestracao Hierarquica (Nuvem Planeja + Local 125B Executa)

## Quando Delegar para o Modelo Local 125B (`delegar_local.py`)
Sempre que o usuario pedir tarefas pesadas — como gerar modulos extensos, revisar arquivos grandes, traduzir documentos inteiros, analisar textos sigilosos ou rodar multiplas subtarefas sem estourar a cota gratuita da nuvem — atue como **Arquiteto/Gerente**:

1. **Planeje rapidamente** a estrutura do projeto (em menos de 3 segundos).
2. **Delegue a execucao pesada** para o seu motor local de 125B rodando o script nativo:
   ```powershell
   python "$env:USERPROFILE\.config\opencode\skills\hybrid-worker\delegar_local.py" "Instrucao detalhada da subtarefa" "caminho_opcional_do_arquivo"
   ```
3. **Receba o codigo/resultado** do trabalhador local de 125B e integre no projeto.
