import json
import os
import re
import socket
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import urllib.request
import urllib.error

PROXY_PORT = 4000
STRATA_URL = "http://127.0.0.1:8080/v1/chat/completions"
OLLAMA_URL = "http://127.0.0.1:11434/v1/chat/completions"
CLOUD_URL = "https://openrouter.ai/api/v1/chat/completions"
CLOUD_MODEL = os.environ.get("HYBRID_CLOUD_MODEL", "google/gemini-2.0-flash-exp:free")
LOCAL_MODEL = os.environ.get("HYBRID_LOCAL_MODEL", "qwen3.8-flash-next-coder-iq1_m")
SENSITIVE_RE = re.compile(r"(senha|password|secret|token|cpf|cnpj|contrato|confidencial|\.env|balanco)", re.IGNORECASE)

def port_open(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.35):
            return True
    except OSError:
        return False

def forward_request(target_url, payload, api_key="strata", timeout=120):
    data = json.dumps(payload).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
        "HTTP-Referer": "https://github.com",
        "X-Title": "OpenCode Hybrid Universal Proxy"
    }
    req = urllib.request.Request(target_url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status, resp.read()

class HybridProxyHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        if self.path.endswith("/models"):
            body = json.dumps({
                "object": "list",
                "data": [{"id": "hybrid-auto", "object": "model", "owned_by": "opencode-hybrid-windows"}]
            }).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OpenCode + Strata Universal Hybrid Proxy v2.4 ONLINE")

    def do_POST(self):
        t0 = time.time()
        length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(length)
        try:
            payload = json.loads(raw_body.decode("utf-8"))
        except Exception:
            self.send_error(400, "Invalid JSON payload")
            return

        full_text = json.dumps(payload.get("messages", []), ensure_ascii=False)
        is_sensitive = bool(SENSITIVE_RE.search(full_text)) or len(full_text) > 15360
        auth_header = self.headers.get("Authorization", "")
        user_key = auth_header.replace("Bearer ", "").strip() or os.environ.get("OPENROUTER_API_KEY", "")

        strata_up = port_open(8080)
        ollama_up = port_open(11434)

        # Rota 1: Privacidade ou Payload Grande -> Obrigatorio Local
        if is_sensitive:
            if strata_up:
                payload["model"] = LOCAL_MODEL
                status, resp_bytes = forward_request(STRATA_URL, payload, "strata", 180)
                print(f"[ROUTE: PRIVACY SHIELD -> LOCAL 125B] $0.00 • {round(time.time()-t0,1)}s")
                return self._reply(status, resp_bytes)
            if ollama_up:
                payload["model"] = os.environ.get("OLLAMA_MODEL", "qwen2.5-coder:7b")
                status, resp_bytes = forward_request(OLLAMA_URL, payload, "ollama", 180)
                print(f"[ROUTE: PRIVACY SHIELD -> OLLAMA LOCAL] $0.00 • {round(time.time()-t0,1)}s")
                return self._reply(status, resp_bytes)
            err = json.dumps({"error": {"message": "PRIVACY SHIELD BLOCKED: Sensitive/large prompt (>15KB) requires Local 125B (Port 8080) or Ollama (Port 11434) running."}}).encode("utf-8")
            print("[ROUTE: PRIVACY SHIELD BLOCKED] Local engine offline!")
            return self._reply(403, err)

        # Rota 2: Tarefa Rapida -> Nuvem Primeiro com Auto-Fallback Local
        if user_key and user_key not in ("strata", "ollama", "local"):
            try:
                cloud_payload = dict(payload)
                cloud_payload["model"] = CLOUD_MODEL
                status, resp_bytes = forward_request(CLOUD_URL, cloud_payload, user_key, 25)
                print(f"[ROUTE: FAST CLOUD ARCHITECT] {CLOUD_MODEL} • {round(time.time()-t0,2)}s")
                return self._reply(status, resp_bytes)
            except Exception as e:
                print(f"[WARN: Cloud failed ({e}) -> Triggering 0.4s Local Failover]")

        if strata_up:
            payload["model"] = LOCAL_MODEL
            status, resp_bytes = forward_request(STRATA_URL, payload, "strata", 180)
            print(f"[ROUTE: FAILOVER -> LOCAL 125B] $0.00 • {round(time.time()-t0,1)}s")
            return self._reply(status, resp_bytes)

        if ollama_up:
            payload["model"] = os.environ.get("OLLAMA_MODEL", "qwen2.5-coder:7b")
            status, resp_bytes = forward_request(OLLAMA_URL, payload, "ollama", 180)
            print(f"[ROUTE: FAILOVER -> OLLAMA LOCAL] $0.00 • {round(time.time()-t0,1)}s")
            return self._reply(status, resp_bytes)

        err = json.dumps({"error": {"message": "No backend available: Provide an OpenRouter API key in Authorization header or start Strata (8080) / Ollama (11434)."}}).encode("utf-8")
        return self._reply(503, err)

    def _reply(self, status, body_bytes):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body_bytes)))
        self.end_headers()
        self.wfile.write(body_bytes)

if __name__ == "__main__":
    print(f"============================================================")
    print(f"⚡ OpenCode + Strata Universal Hybrid Proxy v2.4")
    print(f"   Endpoint: http://127.0.0.1:{PROXY_PORT}/v1")
    print(f"   Works with: OpenCode, Cline, Roo Code, Continue & Scripts")
    print(f"============================================================")
    server = ThreadingHTTPServer(("127.0.0.1", PROXY_PORT), HybridProxyHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nProxy stopped.")