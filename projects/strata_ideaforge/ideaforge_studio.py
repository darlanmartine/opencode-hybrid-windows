import ast
import json
import sqlite3
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict

from src.audit_ledger import SignedAuditLedger

OUT_DIR = Path("projects/strata_ideaforge")
OUT_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = OUT_DIR / "ideas_vault.db"
LLM_URL = "http://localhost:4000/v1/chat/completions"
HEADERS = {"Content-Type": "application/json", "Authorization": "Bearer sk-strata-local"}
PORT = 4060

def init_db() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("""
        CREATE TABLE IF NOT EXISTS ideas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT,
            title TEXT,
            raw_idea TEXT,
            blueprint_json TEXT,
            prototype_code TEXT,
            go_to_market TEXT,
            total_ms REAL,
            signature TEXT
        )
    """)
    conn.commit()
    return conn

def ask_gpu(system_prompt: str, user_prompt: str, json_mode: bool = False, max_tokens: int = 360) -> tuple[str, float]:
    t0 = time.perf_counter()
    payload: Dict[str, Any] = {
        "model": "hybrid-neuro-symbolic-v6",
        "max_tokens": max_tokens,
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    req = urllib.request.Request(LLM_URL, data=json.dumps(payload).encode("utf-8"), headers=HEADERS, method="POST")
    with urllib.request.urlopen(req, timeout=120) as resp:
        raw = json.loads(resp.read().decode("utf-8"))
    content = raw["choices"][0]["message"]["content"].strip()
    return content, round((time.perf_counter() - t0) * 1000, 2)

def run_cognitive_council(idea_text: str) -> Dict[str, Any]:
    t_start = time.perf_counter()
    ledger = SignedAuditLedger(secret_key="strata-ideaforge-2027")

    # 1. Arquiteto de Produto (JSON Estrito)
    bp_raw, ms1 = ask_gpu(
        "Voce e um Arquiteto de Produto e Negocios. Retorne JSON estrito com: nome_projeto, problema_resolvido, publico_alvo, stack_recomendada, potencial_receita.",
        f"Ideia do fundador: {idea_text}",
        json_mode=True,
        max_tokens=260,
    )
    blueprint = json.loads(bp_raw)

    # 2. Engenheiro Chefe Python (Codigo Validado AST)
    code_raw, ms2 = ask_gpu(
        "Voce e um Engenheiro Python Senior. Escreva o nucleo funcional (classe ou funcoes principais) dessa ideia em Python limpo, zero-bloat, sem markdown.",
        f"Projeto: {blueprint.get('nome_projeto', 'StrataModule')} | Descricao: {idea_text}",
        json_mode=False,
        max_tokens=420,
    )
    ast_valid = True
    try:
        ast.parse(code_raw)
    except SyntaxError:
        ast_valid = False

    # 3. Estrategista de Execucao & Vendas
    gtm_raw, ms3 = ask_gpu(
        "Voce e um Estrategista de Crescimento B2B. Escreva em 4 topicos curtos e praticos: (1) MVP em 48h, (2) Como conseguir os 3 primeiros clientes/usuarios, (3) Pitch comercial de 2 linhas.",
        f"Projeto: {json.dumps(blueprint, ensure_ascii=False)}",
        json_mode=False,
        max_tokens=300,
    )

    total_ms = round((time.perf_counter() - t_start) * 1000, 2)
    receipt = ledger.record_event(route="IDEAFORGE_4_AGENTS", redacted_count=0, latency_ms=total_ms)

    # Salva arquivo fisico do prototipo + banco SQLite
    slug = "".join(c if c.isalnum() else "_" for c in str(blueprint.get("nome_projeto", "projeto"))[:24]).strip("_").lower() or "projeto"
    proto_path = OUT_DIR / f"{slug}_mvp.py"
    proto_path.write_text(f"# Gerado pelo Strata IdeaForge | AST Valid={ast_valid}\n{code_raw}\n", encoding="utf-8")

    conn = init_db()
    conn.execute(
        "INSERT INTO ideas (created_at, title, raw_idea, blueprint_json, prototype_code, go_to_market, total_ms, signature) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (datetime.now(timezone.utc).isoformat(), str(blueprint.get("nome_projeto", "Ideia")), idea_text, json.dumps(blueprint, ensure_ascii=False), code_raw, gtm_raw, total_ms, receipt["signature"]),
    )
    conn.commit()
    conn.close()

    return {
        "blueprint": blueprint,
        "prototype_file": str(proto_path),
        "ast_valid": ast_valid,
        "prototype_code": code_raw,
        "go_to_market": gtm_raw,
        "timings_ms": {"arquiteto": ms1, "engenheiro": ms2, "estrategista": ms3, "total": total_ms},
        "signature": receipt["signature"],
    }

HTML_PAGE = """<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><title>Strata IdeaForge ? Conselho Cognitivo Local</title>
<style>
  body { font-family: 'Segoe UI', system-ui, sans-serif; background: #0B1120; color: #F8FAFC; margin: 0; padding: 32px; }
  .wrap { max-width: 1080px; margin: 0 auto; }
  h1 { color: #38BDF8; margin-bottom: 4px; }
  .sub { color: #94A3B8; margin-bottom: 20px; }
  textarea { width: 100%; height: 95px; background: #111827; border: 1px solid #334155; color: #F8FAFC; padding: 14px; border-radius: 10px; font-size: 14px; box-sizing: border-box; }
  button { margin-top: 12px; background: #2563EB; color: white; border: none; padding: 12px 22px; border-radius: 8px; font-weight: 700; cursor: pointer; font-size: 14px; }
  button:disabled { opacity: 0.5; }
  .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 22px; }
  .card { background: #111827; border: 1px solid #1E293B; border-radius: 12px; padding: 18px; }
  .card h3 { color: #34D399; margin-top: 0; }
  pre { background: #0B1120; padding: 12px; border-radius: 8px; overflow-x: auto; color: #E2E8F0; font-size: 12.5px; white-space: pre-wrap; }
</style></head><body><div class="wrap">
  <h1>🧠 Strata IdeaForge — Estúdio Cognitivo de Ideias & Projetos</h1>
  <div class="sub">Digite qualquer ideia abaixo: 3 Agentes na sua GPU (Arquiteto + Engenheiro AST + Estrategista) projetam, codificam e assinam o plano completo.</div>
  <textarea id="idea" placeholder="Ex: Quero criar um sistema que monitora editais e contratos em PDF para pequenas empresas e avisa prazos e multas automaticamente..."></textarea>
  <button id="btnRun" onclick="buildIdea()">🚀 Transformar Ideia em Projeto Completo</button>
  <div id="status" style="margin-top:12px; color:#FBBF24;"></div>
  <div class="grid" id="resGrid" style="display:none;">
    <div class="card"><h3>1. Arquitetura & Viabilidade (JSON)</h3><pre id="bpOut"></pre></div>
    <div class="card"><h3>2. Plano de Execução & Vendas</h3><pre id="gtmOut"></pre></div>
    <div class="card" style="grid-column: span 2;"><h3>3. Protótipo Python Gerado (Validado via AST)</h3><pre id="codeOut"></pre></div>
  </div>
</div>
<script>
async function buildIdea() {
  const btn = document.getElementById('btnRun');
  const st = document.getElementById('status');
  const idea = document.getElementById('idea').value.trim();
  if (!idea) return;
  btn.disabled = true;
  st.textContent = "Conselho Cognitivo trabalhando na RX 6750 XT (Arquiteto -> Engenheiro AST -> Estrategista)...";
  try {
    const r = await fetch('/api/forge', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({idea}) });
    const d = await r.json();
    document.getElementById('resGrid').style.display = 'grid';
    document.getElementById('bpOut').textContent = JSON.stringify(d.blueprint, null, 2);
    document.getElementById('gtmOut').textContent = d.go_to_market;
    document.getElementById('codeOut').textContent = "# Arquivo salvo em: " + d.prototype_file + " | AST OK: " + d.ast_valid + "\n\n" + d.prototype_code;
    st.textContent = "Concluido em " + d.timings_ms.total + " ms | Assinatura HMAC-SHA256: " + d.signature.slice(0, 24) + "...";
  } catch (e) {
    st.textContent = "Erro: " + e;
  }
  btn.disabled = false;
}
</script></body></html>
"""

class IdeaForgeHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(HTML_PAGE.encode("utf-8"))

    def do_POST(self):
        if self.path == "/api/forge":
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            res = run_cognitive_council(body.get("idea", ""))
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps(res, ensure_ascii=False).encode("utf-8"))

if __name__ == "__main__":
    print(f"Strata IdeaForge Studio -> http://localhost:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), IdeaForgeHandler).serve_forever()
