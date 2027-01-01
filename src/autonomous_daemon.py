import ast
import json
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from src.cognitive_trainer import CognitiveBrainTrainer

URL = "http://localhost:4000/v1/chat/completions"
HEADERS = {"Content-Type": "application/json", "Authorization": "Bearer sk-strata-local"}
LOG_FILE = Path("AUTONOMOUS_LOG.md")
OUT_PROJECTS = Path("projects/autonomous_builds")
OUT_PROJECTS.mkdir(parents=True, exist_ok=True)

MISSION_QUEUE: List[Dict[str, str]] = [
    {
        "topic": "Extracao Automatizada de Contratos e Notas Fiscais em PDF com LGPD",
        "build_task": "Crie uma classe Python ContractRiskScanner que analisa texto de contrato, detecta multas/prazos e mascara CPFs/CNPJs, com assert no __main__. Retorne APENAS codigo Python.",
    },
    {
        "topic": "Monitoramento de Seguranca AppSec e Auditoria de Repositorios Git",
        "build_task": "Crie uma classe Python DependencySecurityAuditor que valida imports perigosos via ast.parse e gera relatorio dict, com assert no __main__. Retorne APENAS codigo Python.",
    },
    {
        "topic": "Automacao Comercial B2B e Geracao de Propostas Tecnicas com ROI",
        "build_task": "Crie uma classe Python ROICalculatorB2B que calcula economia mensal e payback de automacao IA para empresas, com assert no __main__. Retorne APENAS codigo Python.",
    },
    {
        "topic": "Otimizacao de Cache Semantico e Roteamento Hibrido Baixo Custo",
        "build_task": "Crie uma classe Python SemanticCacheManager com expiracao TTL e hit-rate metrics, com assert no __main__. Retorne APENAS codigo Python.",
    },
]

def ensure_gateway() -> None:
    try:
        urllib.request.urlopen("http://localhost:4000/stats", timeout=1.5)
    except Exception:
        subprocess.Popen([sys.executable, "proxy_hibrido.py"], cwd=".")
        for _ in range(15):
            time.sleep(0.5)
            try:
                urllib.request.urlopen("http://localhost:4000/stats", timeout=1.0)
                return
            except Exception:
                continue

def call_ai(system: str, prompt: str, max_tokens: int = 450) -> str:
    payload = {
        "model": "hybrid-neuro-symbolic-v6",
        "max_tokens": max_tokens,
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
    }
    req = urllib.request.Request(URL, data=json.dumps(payload).encode("utf-8"), headers=HEADERS, method="POST")
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"].strip()

def test_sandbox(code: str) -> bool:
    try:
        ast.parse(code)
    except SyntaxError:
        return False
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tmp:
        tmp.write(code)
        tmp_path = tmp.name
    try:
        p = subprocess.run([sys.executable, tmp_path], capture_output=True, text=True, timeout=8)
        return p.returncode == 0
    except Exception:
        return False
    finally:
        Path(tmp_path).unlink(missing_ok=True)

def run_forever(sleep_between_cycles: int = 4) -> None:
    ensure_gateway()
    trainer = CognitiveBrainTrainer()
    print("=========================================================================")
    print("  STRATA AUTONOMOUS DAEMON ? EXECUCAO CONTINUA (Ctrl+C PARA PARAR)")
    print("=========================================================================")
    if not LOG_FILE.exists():
        LOG_FILE.write_text("# Strata Autonomous Daemon ? Diario de Execucao & Aprendizado\n\n", encoding="utf-8")

    cycle = 0
    try:
        while True:
            mission = MISSION_QUEUE[cycle % len(MISSION_QUEUE)]
            cycle += 1
            t0 = time.perf_counter()
            now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
            print(f"\n[CICLO #{cycle}] Estudando e Construindo: {mission['topic']}...")

            # 1. Absorve conhecimento estrategico e tecnico
            knowledge = call_ai(
                "Principal AI Engineer & B2B Strategist. Entregue arquitetura, melhores praticas e oportunidade comercial em 5 pontos densos.",
                f"Tema: {mission['topic']}",
                max_tokens=420,
            )
            trainer.store_gold_example("AUTONOMOUS_STUDY", mission["topic"], knowledge, score=1.5)

            # 2. Constroi modulo Python funcional e valida em Sandbox
            code = call_ai(
                "Engenheiro Python Senior. Retorne APENAS codigo Python puro sem markdown, com class, def e assert funcional no __main__.",
                mission["build_task"],
                max_tokens=480,
            )
            sandbox_ok = test_sandbox(code)
            saved_file = "N/A"
            if sandbox_ok:
                fname = OUT_PROJECTS / f"module_cycle_{cycle:03d}.py"
                fname.write_text(f"# Auto-built by Strata Autonomous Daemon | Cycle #{cycle}\n{code}\n", encoding="utf-8")
                saved_file = fname.as_posix()
                trainer.store_gold_example("AUTONOMOUS_CODE", mission["build_task"], code, score=2.0)

            elapsed = round(time.perf_counter() - t0, 2)
            stats = trainer.get_memory_stats()
            entry = (
                f"## Ciclo #{cycle} ({now_str}) ? {elapsed}s\n"
                f"- **Tema:** {mission['topic']}\n"
                f"- **Modulo Gerado & Validado (Sandbox):** `{saved_file}` (`OK={sandbox_ok}`)\n"
                f"- **Total de Conhecimentos na Memoria Local:** `{stats['learned_patterns']}`\n\n"
            )
            with LOG_FILE.open("a", encoding="utf-8") as f:
                f.write(entry)

            print(f"[CICLO #{cycle} CONCLUIDO em {elapsed}s] Sandbox={sandbox_ok} | Arquivo={saved_file} | Memoria Total={stats['learned_patterns']}")
            time.sleep(sleep_between_cycles)
    except KeyboardInterrupt:
        print("\n[PARADO PELO USUARIO] Todo o aprendizado e os modulos gerados foram salvos com seguranca!")

if __name__ == "__main__":
    run_forever()
