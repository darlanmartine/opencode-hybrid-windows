# -*- coding: utf-8 -*-
import os, sys, threading, webbrowser, urllib.request, urllib.parse, time, json, http.server, socketserver
from strata_license import get_hwid, validar_serial

app_data = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "StrataBlindagem")
os.makedirs(app_data, exist_ok=True)
os.chdir(app_data)

LIC_FILE = os.path.join(app_data, "license.key")
HWID_ATUAL = get_hwid()

def esta_ativado():
    if not os.path.exists(LIC_FILE):
        return False
    with open(LIC_FILE, "r", encoding="utf-8") as f:
        return validar_serial(HWID_ATUAL, f.read().strip())

import part1_backend
part1_backend.DB_PATH = os.path.join(app_data, "strata_final.db")
part1_backend.init_db()

import StrataBlindagem_Final
StrataBlindagem_Final.DB_PATH = part1_backend.DB_PATH

ACTIVATION_HTML = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head><meta charset="UTF-8"><title>Ativação — Strata Blindagem LGPD</title>
<style>
  body {{ margin:0; font-family:'Segoe UI',sans-serif; background:linear-gradient(135deg,#e0f2fe,#f8fafc); display:flex; align-items:center; justify-content:center; min-height:100vh; color:#0f172a; }}
  .card {{ background:#fff; border:1px solid #cbd5e1; border-radius:18px; padding:36px; max-width:480px; width:92%; box-shadow:0 15px 35px rgba(15,23,42,0.08); text-align:center; }}
  .badge {{ background:#ecfdf5; color:#059669; border:1px solid #a7f3d0; padding:4px 12px; border-radius:999px; font-size:12px; font-weight:700; display:inline-block; margin-bottom:12px; }}
  h1 {{ font-size:22px; margin:0 0 10px; }}
  p {{ font-size:14px; color:#475569; line-height:1.5; margin:0 0 18px; }}
  .hwid-box {{ background:#f1f5f9; border:1.5px dashed #94a3b8; padding:12px; border-radius:10px; font-family:Consolas,monospace; font-size:16px; font-weight:800; color:#1d4ed8; margin-bottom:16px; user-select:all; }}
  input {{ width:100%; padding:12px; border:1px solid #cbd5e1; border-radius:10px; font-family:Consolas,monospace; font-size:14px; text-align:center; margin-bottom:14px; box-sizing:border-box; }}
  button {{ width:100%; background:#059669; color:#fff; border:none; padding:12px; border-radius:10px; font-size:14px; font-weight:700; cursor:pointer; }}
  button:hover {{ background:#047857; }}
  .err {{ color:#dc2626; font-size:13px; font-weight:600; margin-top:10px; }}
</style></head>
<body><div class="card">
  <div class="badge">STRATA SOVEREIGN ENTERPRISE</div>
  <h1>Ativação de Licença Corporativa</h1>
  <p>Envie o <strong>Código desta Máquina (HWID)</strong> abaixo para o suporte comercial para receber sua Chave de Ativação vitalícia:</p>
  <div class="hwid-box" id="hwid">{HWID_ATUAL}</div>
  <input type="text" id="serialInput" placeholder="Cole sua chave: PRO-XXXX-XXXX-XXXX-XXXX">
  <button onclick="ativar()">Ativar Licença Agora</button>
  <div class="err" id="msg"></div>
</div>
<script>
  async function ativar() {{
    const serial = document.getElementById('serialInput').value.trim();
    const r = await fetch('/activate', {{ method:'POST', headers:{{'Content-Type':'application/json'}}, body:JSON.stringify({{serial}}) }});
    const d = await r.json();
    if (d.ok) {{ location.reload(); }}
    else {{ document.getElementById('msg').innerText = "Chave inválida para esta máquina. Verifique e tente novamente."; }}
  }}
</script></body></html>"""

class LicensedHandler(StrataBlindagem_Final.Handler):
    def do_GET(self):
        p = urllib.parse.urlparse(self.path)
        if p.path == "/status":
            return super().do_GET()
        if not esta_ativado():
            self.send_response(200)
            self.send_header("Content-type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(ACTIVATION_HTML.encode("utf-8"))
            return
        return super().do_GET()

    def do_POST(self):
        if self.path == "/activate":
            raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            serial = json.loads(raw.decode("utf-8")).get("serial", "")
            if validar_serial(HWID_ATUAL, serial):
                with open(LIC_FILE, "w", encoding="utf-8") as f:
                    f.write(serial.strip().upper())
                return self._json(200, {"ok": True})
            return self._json(400, {"ok": False})
        if not esta_ativado():
            return self._json(403, {"error": "Licença não ativada"})
        return super().do_POST()

def abrir_quando_pronto(port):
    url = f"http://127.0.0.1:{port}"
    for _ in range(30):
        try:
            urllib.request.urlopen(f"{url}/status", timeout=1)
            webbrowser.open(url)
            return
        except Exception:
            time.sleep(0.2)

if __name__ == "__main__":
    PORT = 8090
    httpd = StrataBlindagem_Final.Server(("127.0.0.1", PORT), LicensedHandler)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    threading.Thread(target=abrir_quando_pronto, args=(PORT,), daemon=True).start()
    try:
        t.join()
    except KeyboardInterrupt:
        httpd.shutdown()
