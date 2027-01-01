import ast
import json
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List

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

def scan_repo_capabilities() -> str:
    caps: List[str] = []
    for folder in ("src", "projects"):
        p = Path(folder)
        if not p.exists():
            continue
        for py in sorted(p.rglob("*.py"))[:15]:
            try:
                tree = ast.parse(py.read_text(encoding="utf-8", errors="ignore"))
                defs = [n.name for n in tree.body if isinstance(n, (ast.ClassDef, ast.FunctionDef))]
                if defs:
                    caps.append(f"- {py.as_posix()}: {', '.join(defs[:6])}")
            except Exception:
                continue
    return "\n".join(caps[:18]) or "- src/audit_ledger.py: SignedAuditLedger"

def ask_gpu(system_prompt: str, user_prompt: str, json_mode: bool = False, max_tokens: int = 420) -> tuple[str, float]:
    t0 = time.perf_counter()
    payload: Dict[str, Any] = {
        "model": "hybrid-neuro-symbolic-v6",
        "max_tokens": max_tokens,
        "temperature": 0.15,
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

def verify_in_sandbox(code: str) -> tuple[bool, str]:
    try:
        ast.parse(code)
    except SyntaxError as e:
        return False, f"SyntaxError: {e}"
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tmp:
        tmp.write(code)
        tmp_path = tmp.name
    try:
        proc = subprocess.run([sys.executable, tmp_path], capture_output=True, text=True, timeout=8)
        if proc.returncode == 0:
            return True, "AST + Sandbox Execution OK"
        return False, (proc.stderr or "Runtime error")[:200]
    except Exception as e:
        return False, str(e)
    finally:
        Path(tmp_path).unlink(missing_ok=True)

def ensure_gpu_server() -> None:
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

def run_super_intelligence(idea_text: str) -> Dict[str, Any]:
    ensure_gpu_server()
    t_start = time.perf_counter()
    ledger = SignedAuditLedger(secret_key="strata-super-intelligence-2027")
    repo_map = scan_repo_capabilities()

    # 1. Arquiteto Cognitivo com Contexto Real do Repositorio (RAG Local)
    bp_raw, ms1 = ask_gpu(
        "Voce e um Arquiteto Chefe de IA. Analise a ideia e os modulos ja existentes no repositorio. Retorne JSON estrito com: nome_projeto, problema_resolvido, modulos_reutilizados (lista), diferenciales_tecnicos (lista), potencial_receita.",
        f"Ideia: {idea_text}\n\nModulos disponiveis no repositorio:\n{repo_map}",
        json_mode=True,
        max_tokens=300,
    )
    blueprint = json.loads(bp_raw)

    # 2. Engenheiro V1 (Prototipo Inicial)
    code_v1, ms2 = ask_gpu(
        "Engenheiro Python Senior. Escreva uma implementacao funcional completa (classes, type hints, docstrings e um bloco if __name__ == '__main__': com assert de auto-teste). Retorne APENAS codigo Python limpo sem markdown.",
        f"Blueprint: {json.dumps(blueprint, ensure_ascii=False)}\nIdeia: {idea_text}",
        max_tokens=480,
    )

    # 3. Auto-Critica & Refinamento Recursivo V2 (System-2 Thinking)
    critique_raw, ms3 = ask_gpu(
        "Voce e um Revisor Principal de Engenharia (Staff Engineer). Aponte em 3 bullets curtos: falhas de borda, melhorias de seguranca/LGPD e como deixar o codigo mais robusto.",
        f"Codigo V1:\n{code_v1[:2200]}",
        max_tokens=220,
    )

    code_v2, ms4 = ask_gpu(
        "Engenheiro Python Senior. Reescreva o codigo incorporando TODAS as melhorias da revisao tecnica e garantindo um auto-teste assert funcional no __main__. Retorne APENAS codigo Python puro sem markdown.",
        f"Codigo V1:\n{code_v1[:2000]}\n\nRevisao Tecnica:\n{critique_raw}",
        max_tokens=520,
    )

    sandbox_ok, sandbox_msg = verify_in_sandbox(code_v2)
    final_code = code_v2 if sandbox_ok else code_v1
    if not sandbox_ok:
        sandbox_ok, sandbox_msg = verify_in_sandbox(code_v1)

    # 4. Estrategista de Execucao & Monetizacao
    gtm_raw, ms5 = ask_gpu(
        "Estrategista de Produto & Negocios. Entregue em 4 topicos objetivos: (1) Plano de execucao em 48h, (2) Como monetizar ou apresentar para empresas, (3) Pitch de 2 linhas.",
        f"Projeto: {json.dumps(blueprint, ensure_ascii=False)}",
        max_tokens=280,
    )

    total_ms = round((time.perf_counter() - t_start) * 1000, 2)
    receipt = ledger.record_event(route="SUPER_INTELLIGENCE_V2", redacted_count=0, latency_ms=total_ms)

    slug = "".join(c if c.isalnum() else "_" for c in str(blueprint.get("nome_projeto", "projeto"))[:24]).strip("_").lower() or "projeto"
    proto_path = OUT_DIR / f"{slug}_v2_verified.py"
    proto_path.write_text(f"# Strata Super-Intelligence V2 | Sandbox: {sandbox_msg}\n{final_code}\n", encoding="utf-8")

    conn = init_db()
    conn.execute(
        "INSERT INTO ideas (created_at, title, raw_idea, blueprint_json, prototype_code, go_to_market, total_ms, signature) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (datetime.now(timezone.utc).isoformat(), str(blueprint.get("nome_projeto", "Ideia")), idea_text, json.dumps(blueprint, ensure_ascii=False), final_code, gtm_raw, total_ms, receipt["signature"]),
    )
    conn.commit()
    conn.close()

    return {
        "blueprint": blueprint,
        "critique": critique_raw,
        "prototype_file": str(proto_path),
        "sandbox_status": sandbox_msg,
        "prototype_code": final_code,
        "go_to_market": gtm_raw,
        "timings_ms": {"arquiteto": ms1, "eng_v1": ms2, "critico": ms3, "eng_v2": ms4, "estrategista": ms5, "total": total_ms},
        "signature": receipt["signature"],
    }

HTML_PAGE = """<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><title>Strata Super-Intelligence Studio v2.0</title>
<style>
  body { font-family: 'Segoe UI', system-ui, sans-serif; background: #0B1120; color: #F8FAFC; margin: 0; padding: 28px; }
  .wrap { max-width: 1140px; margin: 0 auto; }
  h1 { color: #38BDF8; margin-bottom: 4px; }
  .sub { color: #94A3B8; margin-bottom: 18px; }
  textarea { width: 100%; height: 90px; background: #111827; border: 1px solid #334155; color: #F8FAFC; padding: 14px; border-radius: 10px; font-size: 14px; box-sizing: border-box; }
  button { margin-top: 10px; background: linear-gradient(90deg, #2563EB, #7C3AED); color: white; border: none; padding: 12px 24px; border-radius: 8px; font-weight: 700; cursor: pointer; font-size: 14px; }
  button:disabled { opacity: 0.5; }
  .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 20px; }
  .card { background: #111827; border: 1px solid #1E293B; border-radius: 12px; padding: 16px; }
  .card h3 { color: #34D399; margin-top: 0; font-size: 15px; }
  pre { background: #0B1120; padding: 12px; border-radius: 8px; overflow-x: auto; color: #E2E8F0; font-size: 12px; white-space: pre-wrap; }
</style></head><body><div class="wrap">
  <h1>🧠 Strata Super-Intelligence Studio v2.0 (RAG Local + System-2 + Sandbox)</h1>
  <div class="sub">5 Agentes Cognitivos na sua RX 6750 XT: Indexa seu repositório → Projeta Arquitetura → Gera V1 → Auto-Critica → Refina V2 e Testa em Sandbox!</div>
  <textarea id="idea" placeholder="Descreva qualquer ideia complexa ou desafio tecnico aqui..."></textarea>
  <button id="btnRun" onclick="buildIdea()">⚡ Ativar Super-Inteligência Recursiva (5 Agentes)</button>
  <div id="status" style="margin-top:12px; color:#FBBF24; font-weight:600;"></div>
  <div class="grid" id="resGrid" style="display:none;">
    <div class="card"><h3>1. Arquitetura & Módulos Reutilizados (RAG Local)</h3><pre id="bpOut"></pre></div>
    <div class="card"><h3>2. Auto-Crítica Técnica (Staff Reviewer)</h3><pre id="critOut"></pre></div>
    <div class="card" style="grid-column: span 2;"><h3>3. Código Final V2 (Refinado + Validado em Sandbox)</h3><pre id="codeOut"></pre></div>
    <div class="card" style="grid-column: span 2;"><h3>4. Plano de Execução & Monetização</h3><pre id="gtmOut"></pre></div>
  </div>
</div>
<script>
async function buildIdea() {
  const btn = document.getElementById('btnRun');
  const st = document.getElementById('status');
  const idea = document.getElementById('idea').value.trim();
  if (!idea) { st.textContent = 'Digite uma ideia acima antes de clicar.'; return; }
  btn.disabled = true;
  st.textContent = 'Executando Loop Recursivo V1 -> Auto-Critica -> V2 + Teste Sandbox na GPU...';
  try {
    const r = await fetch('/api/forge', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({idea}) });
    const d = await r.json();
    if (!r.ok || d.error) { st.textContent = 'Erro: ' + (d.error || r.status); btn.disabled = false; return; }
    document.getElementById('resGrid').style.display = 'grid';
    document.getElementById('bpOut').textContent = JSON.stringify(d.blueprint, null, 2);
    document.getElementById('critOut').textContent = d.critique;
    document.getElementById('codeOut').textContent = '# Salvo em: ' + d.prototype_file + ' | Status: ' + d.sandbox_status + String.fromCharCode(10, 10) + d.prototype_code;
    document.getElementById('gtmOut').textContent = d.go_to_market;
    st.textContent = 'Concluido em ' + d.timings_ms.total + ' ms | ' + d.sandbox_status + ' | HMAC: ' + d.signature.slice(0, 22) + '...';
  } catch (e) {
    st.textContent = 'Erro de conexao: ' + e;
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
            try:
                res = run_super_intelligence(body.get("idea", ""))
                code = 200
            except Exception as exc:
                res = {"error": str(exc)}
                code = 500
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps(res, ensure_ascii=False).encode("utf-8"))

if __name__ == "__main__":
    print(f"Strata Super-Intelligence Studio v2.0 -> http://localhost:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), IdeaForgeHandler).serve_forever()
