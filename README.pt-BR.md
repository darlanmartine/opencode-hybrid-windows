<div align="right"><b>🌐 Idioma:</b> <a href="README.md">🇺🇸 English</a> | 🇧🇷 Português</div>

<p align="center"><img src="assets/hero_banner.png" alt="Hero Banner" width="100%"></p>

<p align="center"><a href="https://github.com/darlanmartine/opencode-hybrid-windows/releases/latest"><img src="https://img.shields.io/badge/Baixar_Cockpit-v5.0.0_(.EXE)-2ea44f?style=for-the-badge" alt="Baixar v5.0.0"></a>
  <a href="https://ko-fi.com/darlanmartinsmorais"><img src="https://img.shields.io/badge/Support_My_Work-Ko--fi_%2F_Pix-ff5e5b?style=for-the-badge&logo=ko-fi&logoColor=white" alt="Apoiar Projeto"></p>

## 🔥 Destaques & Cockpit Visual

* **Inferência Dividida "Draft & Pass":** Micro-IA Local (1B–4B) gera núcleo lógico/matemático enxuto; IA da rede expande a resposta completa em streaming SSE.
* **Camada Neuro-Simbólica Dupla (AST Pré e Pós):** Detecção e cálculo determinístico via AST seguro (`ast.parse` sem `eval`), máscara de dados sensíveis/PII (CPF, e-mails, chaves API) e validação automática de blocos Python retornados pela IA.
* **Performance & Resiliência:** Cache LRU em memória (OrderedDict, limite 256 entradas) para respostas instantâneas (`< 5ms`) em prompts repetidos. Detecção de portas locais com timeout ultracurto (`0.15s`) e fallback automático entre múltiplos modelos gratuitos na rede (`OpenRouter`) e o motor local, nunca fechando a conexão abruptamente em caso de erro HTTP.
* **-97% Overhead de Contexto:** Enxuga o carregamento inicial de 15.826 para ~600 tokens.
* **Orquestração Multi-Agente:** A IA da nuvem delega tarefas pesadas/privadas para o modelo local 125B com auto-fallback em 0,4s.
* **Limpeza de RAM com 1 Clique:** Libera ~19,5 GB de RAM em 2 segundos antes de abrir jogos ou apps pesados.

<p align="center"><img src="assets/painel_preview.png" alt="Cockpit UI" width="720"></p>

## 📊 Benchmarks & Consumo de Memória

<p align="center"><img src="assets/performance_benchmark.png" alt="Benchmarks" width="100%"></p>
<p align="center"><img src="assets/hardware_footprint.png" alt="Footprint" width="100%"></p>

## 💻 Roda em Qualquer PC Windows (3 Perfis de Hardware)

<p align="center"><img src="assets/hardware_tiers.png" alt="Hardware Tiers" width="100%"></p>

## 🛠 Instalação Rápida

1. Baixe o **OpenCode-Hybrid-Cockpit.exe** em [Releases v5.0.0](https://github.com/darlanmartine/opencode-hybrid-windows/releases/latest) ou rode `.\install.ps1` no PowerShell.
2. Conecte sua chave gratuita via `/connect` no OpenCode e use gatilhos de 1 palavra (`status`, `doctor`, `clean`, `offline`).

## ☕ Apoie o Desenvolvedor e Este Projeto

Sou um desenvolvedor independente no Brasil criando ferramentas gratuitas, leves e offline de IA e automação para Windows. Todo o código, proxy e executável deste repositório são 100% gratuitos (Licença MIT) para que qualquer pessoa — mesmo em notebooks mais simples — consiga trabalhar sem pagar assinaturas mensais caras.

Se este projeto economizou seu tempo, tokens ou memória RAM, qualquer contribuição apoia diretamente a minha jornada independente e os próximos lançamentos gratuitos:

* 🇧🇷 **Apoio via Pix (Chave Aleatória):** `f78e8393-3aa6-44e1-a6a8-800b90468755`
* 🌍 **Apoio Internacional (Cartão / PayPal):** [Apoiar no Ko-fi](https://ko-fi.com/darlanmartinsmorais)
* 💼 **Contrate Meu Trabalho:** Disponível para suporte técnico remoto, automações em Python/PowerShell e configurações personalizadas — entre em contato pelo e-mail **darlanmartine@gmail.com** ou pelo [GitHub](https://github.com).

## 📜 Licença

**Licença MIT** — Livre para uso pessoal e comercial. Veja [LICENSE](LICENSE).
