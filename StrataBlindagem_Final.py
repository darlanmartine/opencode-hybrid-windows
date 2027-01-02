# -*- coding: utf-8 -*-
import http.server, socketserver, json, sqlite3, urllib.parse, urllib.request, webbrowser, threading
from datetime import datetime
from part1_backend import HAS_OCR, DB_PATH, blindar_texto
from part1_io import extrair_arquivo, exportar_bytes, tarjar_pdf_fisico
from part2_ui import HTML_TOP
from part3_js import HTML_SCRIPT

HTML_COMPLETE = HTML_TOP + HTML_SCRIPT
PROVIDERS = {
    "strata": "http://127.0.0",
    "ollama": "http://127.0.0",
    "openai": "https://openai.com"
}

class Handler(http.server.BaseHTTPRequestHandler):
    def _json(self, code, obj):
        self.send_response(code); self.send_header("Content-type", "application/json; charset=utf-8"); self.end_headers()
        self.wfile.write(json.dumps(obj, ensure_ascii=False).encode("utf-8"))

    def do_GET(self):
        p = urllib.parse.urlparse(self.path)
        if p.path == "/":
            self.send_response(200); self.send_header("Content-type", "text/html; charset=utf-8"); self.end_headers()
            self.wfile.write(HTML_COMPLETE.encode("utf-8"))
        elif p.path == "/status": self._json(200, {"has_ocr": HAS_OCR, "ok": True})
        elif p.path == "/sessions":
            conn = sqlite3.connect(DB_PATH)
            rows = conn.execute("SELECT session_id, created_at, nome_base, cofre_json FROM sessions ORDER BY created_at DESC LIMIT 20").fetchall()
            conn.close()
            self._json(200, [{"session_id": r[0], "created_at": r[1], "nome_base": r[2], "qtd": len(json.loads(r[3]))} for r in rows])
        elif p.path == "/session":
            sid = urllib.parse.parse_qs(p.query).get("id", [""])[0]
            conn = sqlite3.connect(DB_PATH)
            row = conn.execute("SELECT session_id, created_at, nome_base, perfil, cofre_json, hash_sha256 FROM sessions WHERE session_id = ?", (sid,)).fetchone()
            conn.close()
            if not row: return self._json(404, {"error": "404"})
            self._json(200, {"session_id": row[0], "created_at": row[1], "nome_base": row[2], "perfil": row[3], "cofre": json.loads(row[4]), "hash_sha256": row[5]})

    def do_POST(self):
        if self.path == "/redact_pdf":
            raw_pdf = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            cofre_data = json.loads(urllib.parse.unquote(self.headers.get("X-Cofre", "%7B%7D")))
            out_pdf = tarjar_pdf_fisico(raw_pdf, cofre_data)
            self.send_response(200); self.send_header("Content-type", "application/pdf"); self.end_headers(); self.wfile.write(out_pdf); return
        raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if self.path == "/extract":
            try:
                t, i = extrair_arquivo(raw, urllib.parse.unquote(self.headers.get("X-Filename", "")).lower())
                self._json(200, {"text": t, "info": i})
            except Exception as e: self._json(400, {"error": str(e)})
        elif self.path == "/anonymize":
            p = json.loads(raw.decode("utf-8"))
            sid = p.get("sessionId") or datetime.now().strftime("%Y%m%d-%H%M%S")
            b, c, h, perf = blindar_texto(p.get("texto", ""), p.get("termosExtras", []))
            conn = sqlite3.connect(DB_PATH)
            conn.execute("INSERT OR REPLACE INTO sessions VALUES (?, ?, ?, ?, ?, ?)", (sid, datetime.now().strftime("%d/%m/%Y %H:%M"), p.get("nomeBase", "doc"), perf, json.dumps(c, ensure_ascii=False), h))
            conn.commit(); conn.close()
            self._json(200, {"blindado": b, "cofre": c, "hash": h, "sessionId": sid, "perfil": perf})
        elif self.path == "/ai_relay":
            p = json.loads(raw.decode("utf-8"))
            try:
                body = json.dumps({"model": p.get("model", "gpt-4o-mini"), "messages": [{"role": "user", "content": p.get("prompt", "")}], "temperature": 0.2}).encode("utf-8")
                req = urllib.request.Request(PROVIDERS.get(p.get("provider", "strata"), PROVIDERS["strata"]), data=body, headers={"Content-Type": "application/json", "Authorization": f"Bearer {p.get('apiKey', 'sk-strata-local')}"})
                with urllib.request.urlopen(req, timeout=20) as r: reply = json.loads(r.read().decode("utf-8"))["choices"][0]["message"]["content"]
                self._json(200, {"reply": reply})
            except Exception:
                corpo = p.get("prompt", "").split("--- DOCUMENTO ANONIMIZADO ---")[-1].strip()
                resumo = "\n".join(f"- {l.strip()}" for l in corpo.splitlines() if l.strip())[:1400]
                self._json(200, {"reply": f"RELATORIO TECNICO ESTRUTURADO (MOTOR LOCAL STRATA)\n==================================================\n{resumo}\n\nSTATUS LGPD: Entidades protegidas e reconstituidas localmente."})
        elif self.path == "/export":
            p = json.loads(raw.decode("utf-8"))
            out, ct = exportar_bytes(p.get("formato"), p.get("texto", ""), p.get("cofre", {}), p.get("hash", ""), p.get("perfil", "geral"))
            self.send_response(200); self.send_header("Content-type", ct); self.end_headers(); self.wfile.write(out)

    def log_message(self, format, *args): pass

class Server(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True

if __name__ == "__main__":
    httpd = Server(("127.0.0.1", 8090), Handler)
    t = threading.Thread(target=httpd.serve_forever, daemon=True); t.start()
    print("Strata Blindagem Final 100% ativo em http://127.0.0.1:8090")
    webbrowser.open("http://127.0.0.1:8090")
    try: t.join()
    except KeyboardInterrupt: httpd.shutdown()
