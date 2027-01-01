import concurrent.futures
import json
import sys
import time
import urllib.request
from typing import Any, Dict, List

from src.cognitive_trainer import CognitiveBrainTrainer

URL = "http://localhost:4000/v1/chat/completions"
HEADERS = {"Content-Type": "application/json", "Authorization": "Bearer sk-strata-local"}

SWARM_AGENTS = [
    {
        "role": "RESEARCHER_MARKET",
        "system": "Voce e um Analista de Inteligencia de Mercado Global. Entregue insights densos, praticos e acionaveis sem enrolacao.",
        "template": "Quais sao as 5 oportunidades mais lucrativas hoje para aplicar '{topic}' em empresas (B2B Brasil e remoto em dolar), com ticket medio e dor principal?",
    },
    {
        "role": "ARCHITECT_PATTERNS",
        "system": "Voce e um Principal Software Architect. Entregue padroes de engenharia de ponta, boas praticas de seguranca e snippets Python limpos.",
        "template": "Quais sao os padroes arquiteturais mais avancados, armadilhas de producao e melhores praticas de seguranca/escala para '{topic}'?",
    },
    {
        "role": "STRATEGIST_MONETIZATION",
        "system": "Voce e um Estrategista de Produto e Vendas B2B. Foque em execucao rapida em 48h e fechamento de contratos.",
        "template": "Como empacotar '{topic}' em um produto ou servico automatizado pronto para vender em 48 horas, incluindo pitch curto e estrutura de entrega?",
    },
]

def query_swarm_agent(agent: Dict[str, str], topic: str) -> Dict[str, Any]:
    t0 = time.perf_counter()
    prompt = agent["template"].format(topic=topic)
    payload = {
        "model": "hybrid-neuro-symbolic-v6",
        "max_tokens": 550,
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": agent["system"]},
            {"role": "user", "content": prompt},
        ],
    }
    req = urllib.request.Request(URL, data=json.dumps(payload).encode("utf-8"), headers=HEADERS, method="POST")
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    content = data["choices"][0]["message"]["content"].strip()
    return {
        "role": agent["role"],
        "prompt": prompt,
        "content": content,
        "ms": round((time.perf_counter() - t0) * 1000, 2),
    }

def harvest_knowledge(topic: str) -> None:
    print("=========================================================================")
    print(f"  STRATA KNOWLEDGE SWARM ? AQUISICAO PARALELA DE INTELIGENCIA")
    print(f"  Topico: {topic}")
    print("=========================================================================")
    t_start = time.perf_counter()
    trainer = CognitiveBrainTrainer()

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        futures = [ex.submit(query_swarm_agent, ag, topic) for ag in SWARM_AGENTS]
        results = [f.result() for f in concurrent.futures.as_completed(futures)]

    for r in results:
        trainer.store_gold_example(
            domain=f"SWARM_{r['role']}",
            prompt=r["prompt"],
            response=r["content"],
            score=1.5,
        )
        print(f"[SAVED TO PC] {r['role']:24s} | {r['ms']:7.2f} ms | +{len(r['content'])} chars indexados")

    stats = trainer.get_memory_stats()
    total_s = round(time.perf_counter() - t_start, 2)
    print("=========================================================================")
    print(f"  CONCLUIDO EM {total_s}s | Conhecimentos salvos no seu PC: {stats['learned_patterns']}")
    print("=========================================================================")

if __name__ == "__main__":
    topic_arg = " ".join(sys.argv[1:]).strip() or "Automacao Python, Seguranca LGPD e Agentes de IA B2B"
    harvest_knowledge(topic_arg)
