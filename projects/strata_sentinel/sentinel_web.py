import json
import sqlite3
import subprocess
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

OUT_DIR = Path("projects/strata_sentinel")
DB_PATH = OUT_DIR / "sentinel_history.db"
PORT = 4050

def export_sentinel_pdf() -> Path:
    pdf_file = OUT_DIR / "Strata_Sentinel_Audit_Report.pdf"
    doc = SimpleDocTemplate(str(pdf_file), pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    t_style = ParagraphStyle("T", parent=styles["Title"], fontSize=18, textColor=colors.HexColor("#0F172A"))
    s_style = ParagraphStyle("S", parent=styles["Normal"], fontSize=10, textColor=colors.HexColor("#2563EB"), spaceAfter=12)

    story = [
        Paragraph("STRATA SENTINEL ? RELATORIO EXECUTIVO APPSEC & ZERO-TRUST", t_style),
        Paragraph("Auditoria Local GPU (RX 6750 XT) ? Validacao AST ? Assinatura Criptografica HMAC-SHA256", s_style),
    ]
    rows = [["Modulo", "Risco", "Latencia (ms)", "Patch AST", "Assinatura HMAC-SHA256"]]
    if DB_PATH.exists():
        conn = sqlite3.connect(str(DB_PATH))
        cur = conn.execute("SELECT file_path, risk_level, latency_ms, patch_verified, signature FROM scans ORDER BY id DESC LIMIT 20")
        for fp, risk, ms, p_ok, sig in cur.fetchall():
            rows.append([Path(fp).name, risk, f"{ms:.1f}", "VERIFIED" if p_ok else "N/A", sig[:22] + "..."])
        conn.close()

    tbl = Table(rows, colWidths=[125, 65, 80, 75, 165])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(tbl)
    doc.build(story)
    return pdf_file

HTML_UI = """<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><title>Strata Sentinel Web Console</title>
<style>
  body { font-family: 'Segoe UI', system-ui, sans-serif; background: #0B1120; color: #F8FAFC; margin: 0; padding: 32px; }
  .wrap { max-width: 960px; margin: 0 auto; }
  h1 { color: #38BDF8; margin-bottom: 4px; }
  .sub { color: #94A3B8; margin-bottom: 24px; }
  .bar { display: flex; gap: 10px; background: #111827; padding: 16px; border-radius: 12px; border: 1px solid #1E293B; margin-bottom: 20px; }
  input { flex: 1; background: #0B1120; border: 1px solid #334155; color: #F8FAFC; padding: 10px 14px; border-radius: 8px; font-size: 14px; }
  button { background: #2563EB; color: white; border: none; padding: 10px 18px; border-radius: 8px; font-weight: 600; cursor: pointer; }
  button.sec { background: #059669; }
  button:disabled { opacity: 0.5; }
  pre { background: #111827; border: 1px solid #1E293B; padding: 16px; border-radius: 12px; color: #34D399; min-height: 160px; white-space: pre-wrap; }
</style></head><body><div class="wrap">
  <h1>🛡️ Strata Sentinel — Console Web de Auditoria AppSec</h1>
  <div class="sub">Audite qualquer diretório Python localmente na GPU + Gere Patches AST + Exporte PDF Assinado</div>
  <div class="bar">
    <input id="target" value="src" placeholder="Caminho da pasta (ex: src ou C:\meu_projeto)"/>
    <button id="btnScan" onclick="runScan()">▶ Auditar Pasta Agora</button>
    <button class="sec" onclick="window.open('/export-pdf','_blank')">📄 Exportar PDF Assinado</button>
    <button style="background:#475569" onclick="window.open('/report','_blank')">📊 Ver Relatório HTML</button>
  </div>
  <pre id="out">Pronto. Informe uma pasta acima e clique em "Auditar Pasta Agora".</pre>
</div>
<script>
async function runScan() {
  const btn = document.getElementById('btnScan');
  const out = document.getElementById('out');
  const path = document.getElementById('target').value;
  btn.disabled = true;
  out.textContent = "Executando auditoria estática + GPU Vulkan + Auto-Patch AST em: " + path + "...\n";
  try {
    const r = await fetch('/api/scan?path=' + encodeURIComponent(path));
    const d = await r.json();
    out.textContent = d.output || d.error;
  } catch (e) {
    out.textContent = "Erro: " + e;
  }
  btn.disabled = false;
}
</script></body></html>
"""

class SentinelWebHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML_UI.encode("utf-8"))
        elif parsed.path == "/api/scan":
            qs = urllib.parse.parse_qs(parsed.query)
            target = qs.get("path", ["src"])[0]
            proc = subprocess.run(
                [sys.executable, "-m", "projects.strata_sentinel.sentinel_engine", "--path", target],
                capture_output=True, text=True, timeout=180
            )
            body = json.dumps({"output": proc.stdout + proc.stderr}, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(body)
        elif parsed.path == "/export-pdf":
            pdf = export_sentinel_pdf()
            data = pdf.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "application/pdf")
            self.send_header("Content-Disposition", f'inline; filename="{pdf.name}"')
            self.end_headers()
            self.wfile.write(data)
        elif parsed.path == "/report":
            rep = OUT_DIR / "sentinel_report.html"
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(rep.read_bytes() if rep.exists() else b"Execute uma auditoria primeiro.")

if __name__ == "__main__":
    print(f"Strata Sentinel Web Console -> http://localhost:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), SentinelWebHandler).serve_forever()
