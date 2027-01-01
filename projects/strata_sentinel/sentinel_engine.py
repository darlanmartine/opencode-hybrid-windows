import argparse
import ast
import hashlib
import json
import re
import sqlite3
import time
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.audit_ledger import SignedAuditLedger

OUT_DIR = Path("projects/strata_sentinel")
PATCH_DIR = OUT_DIR / "patches"
OUT_DIR.mkdir(parents=True, exist_ok=True)
PATCH_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = OUT_DIR / "sentinel_history.db"
URL = "http://localhost:4000/v1/chat/completions"
HEADERS = {"Content-Type": "application/json", "Authorization": "Bearer sk-strata-local"}

SECRET_PATTERNS = [
    (r"sk-[a-zA-Z0-9]{16,}", "HARDCODED_API_KEY"),
    (r"(?i)(password|senha|secret)\s*=\s*['\"][^'\"]{4,}['\"]", "HARDCODED_SECRET"),
    (r"\beval\s*\(", "DANGEROUS_EVAL"),
    (r"shell\s*=\s*True", "SUBPROCESS_SHELL_TRUE"),
]

def init_db() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("""
        CREATE TABLE IF NOT EXISTS scans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            file_path TEXT,
            file_hash TEXT,
            risk_level TEXT,
            latency_ms REAL,
            patch_verified INTEGER,
            signature TEXT
        )
    """)
    conn.commit()
    return conn

def static_precheck(code: str) -> List[str]:
    return [label for pat, label in SECRET_PATTERNS if re.search(pat, code)]

def post_gpu(payload: Dict[str, Any]) -> Dict[str, Any]:
    req = urllib.request.Request(URL, data=json.dumps(payload).encode("utf-8"), headers=HEADERS, method="POST")
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8"))

def analyze_file_with_gpu(file_path: Path, code: str) -> tuple[Dict[str, Any], float]:
    t0 = time.perf_counter()
    raw = post_gpu({
        "model": "hybrid-neuro-symbolic-v6",
        "response_format": {"type": "json_object"},
        "max_tokens": 240,
        "temperature": 0.1,
        "messages": [
            {
                "role": "system",
                "content": "Voce e um Auditor AppSec Senior. Analise o codigo Python e retorne JSON estrito com: risk_level ('LOW', 'MEDIUM' ou 'HIGH'), summary (1 frase curta) e recommendation (1 melhoria pratica).",
            },
            {"role": "user", "content": f"Arquivo: {file_path.name}\n\n{code[:2800]}"},
        ],
    })
    parsed = json.loads(raw["choices"][0]["message"]["content"])
    return parsed, round((time.perf_counter() - t0) * 1000, 2)

def generate_ast_patch(file_path: Path, code: str, recommendation: str) -> tuple[bool, str]:
    raw = post_gpu({
        "model": "hybrid-neuro-symbolic-v6",
        "max_tokens": 360,
        "temperature": 0.1,
        "messages": [
            {
                "role": "system",
                "content": "Engenheiro AppSec Python. Escreva um helper ou snippet Python seguro aplicando a recomendacao. Retorne APENAS codigo Python valido sem markdown.",
            },
            {"role": "user", "content": f"Arquivo: {file_path.name}\nRecomendacao: {recommendation}\nTrecho:\n{code[:1400]}"},
        ],
    })
    patch_code = raw["choices"][0]["message"]["content"].strip()
    try:
        ast.parse(patch_code)
        out_file = PATCH_DIR / f"{file_path.stem}_fix.py"
        out_file.write_text(f"# Auto-Patch AST Verified for {file_path.name}\n{patch_code}\n", encoding="utf-8")
        return True, out_file.name
    except SyntaxError:
        return False, "-"

def run_sentinel_scan(target_folder: str = "src") -> None:
    print("=========================================================================")
    print(f"  STRATA SENTINEL v2.0 — APPSEC + AUTO-PATCH AST ({target_folder})")
    print("=========================================================================")
    conn = init_db()
    ledger = SignedAuditLedger(secret_key="strata-sentinel-appsec-2027")
    py_files = sorted([p for p in Path(target_folder).glob("*.py") if p.name != "__init__.py"])

    results = []
    for fp in py_files:
        code = fp.read_text(encoding="utf-8", errors="ignore")
        f_hash = hashlib.sha256(code.encode("utf-8")).hexdigest()[:16]
        static_hits = static_precheck(code)
        ai_res, ms = analyze_file_with_gpu(fp, code)
        risk = str(ai_res.get("risk_level", "LOW")).upper()
        if static_hits and risk == "LOW":
            risk = "MEDIUM"

        patch_ok, patch_name = (False, "-")
        if risk in ("MEDIUM", "HIGH"):
            patch_ok, patch_name = generate_ast_patch(fp, code, str(ai_res.get("recommendation", "")))

        receipt = ledger.record_event(route=f"SENTINEL_{fp.name}", redacted_count=len(static_hits), latency_ms=ms)
        assert ledger.verify_event(receipt)

        conn.execute(
            "INSERT INTO scans (timestamp, file_path, file_hash, risk_level, latency_ms, patch_verified, signature) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (receipt["timestamp"], str(fp), f_hash, risk, ms, 1 if patch_ok else 0, receipt["signature"]),
        )
        conn.commit()
        results.append({
            "file": fp.name,
            "hash": f_hash,
            "risk": risk,
            "summary": ai_res.get("summary", ""),
            "rec": ai_res.get("recommendation", ""),
            "patch": patch_name if patch_ok else "N/A",
            "ms": ms,
            "sig": receipt["signature"][:18] + "...",
        })
        print(f"[{risk:6s}] {fp.name:24s} | {ms:7.2f} ms | Patch AST: {patch_name}")

    plt.style.use("dark_background")
    fig, ax = plt.subplots(figsize=(10, 4.5), dpi=150)
    fig.patch.set_facecolor("#0B1120")
    ax.set_facecolor("#111827")
    names = [r["file"] for r in results][::-1]
    times = [r["ms"] for r in results][::-1]
    colors = ["#EF4444" if r["risk"] == "HIGH" else "#F59E0B" if r["risk"] == "MEDIUM" else "#10B981" for r in results][::-1]
    bars = ax.barh(names, times, color=colors, height=0.55)
    ax.set_xlabel("Tempo de Auditoria GPU + AST (ms)", color="#E2E8F0")
    ax.set_title(f"Strata Sentinel v2.0 — Auditoria AppSec ({target_folder})", color="#F8FAFC", fontweight="bold")
    ax.grid(axis="x", linestyle="--", alpha=0.25)
    for bar, v in zip(bars, times):
        ax.text(v + 40, bar.get_y() + bar.get_height()/2, f"{v} ms", va="center", color="#F8FAFC", fontsize=9, fontweight="bold")
    plt.tight_layout()
    plt.savefig(OUT_DIR / "sentinel_chart.png", dpi=150)
    plt.close()

    rows = "".join(
        f"<tr><td><b>{r['file']}</b><br><small>SHA256: {r['hash']}</small></td>"
        f"<td><span class='tag {r['risk']}'>{r['risk']}</span></td>"
        f"<td>{r['summary']}<br><small style='color:#38BDF8'>Recomendacao: {r['rec']}</small></td>"
        f"<td><code>{r['patch']}</code></td><td>{r['ms']} ms</td><td><code>{r['sig']}</code></td></tr>"
        for r in results
    )
    html = f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><title>Strata Sentinel v2.0 — AppSec & Auto-Patch Report</title>
<style>
  body {{ font-family: 'Segoe UI', system-ui, sans-serif; background: #0B1120; color: #F8FAFC; padding: 32px; }}
  .wrap {{ max-width: 1160px; margin: 0 auto; }}
  h1 {{ color: #38BDF8; margin-bottom: 4px; }}
  .sub {{ color: #94A3B8; margin-bottom: 20px; }}
  .box {{ background: #111827; border: 1px solid #1E293B; border-radius: 12px; padding: 16px; margin-bottom: 22px; text-align: center; }}
  img {{ max-width: 100%; border-radius: 8px; }}
  table {{ width: 100%; border-collapse: collapse; background: #111827; border-radius: 12px; overflow: hidden; }}
  th, td {{ padding: 12px 14px; border-bottom: 1px solid #1E293B; text-align: left; vertical-align: top; }}
  th {{ background: #1E293B; color: #38BDF8; }}
  .tag {{ padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; }}
  .LOW {{ background: #064E3B; color: #34D399; }}
  .MEDIUM {{ background: #78350F; color: #FBBF24; }}
  .HIGH {{ background: #7F1D1D; color: #F87171; }}
</style></head><body><div class="wrap">
  <h1>🛡️ Strata Sentinel v2.0 — Auditor Autônomo + Auto-Patch AST</h1>
  <div class="sub">Alvo: {target_folder} • GPU AMD RX 6750 XT • SQLite + HMAC-SHA256</div>
  <div class="box"><img src="sentinel_chart.png" alt="Sentinel Chart"/></div>
  <table><thead><tr><th>Módulo</th><th>Risco</th><th>Diagnóstico & Recomendação IA</th><th>Patch AST</th><th>Latência</th><th>Recibo HMAC</th></tr></thead>
  <tbody>{rows}</tbody></table>
</div></body></html>"""
    (OUT_DIR / "sentinel_report.html").write_text(html, encoding="utf-8")
    print(f"[OK] Relatorio v2.0 salvo em: {OUT_DIR / 'sentinel_report.html'}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--path", default="src", help="Pasta de codigo Python para auditar")
    args = parser.parse_args()
    run_sentinel_scan(args.path)
