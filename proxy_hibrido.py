import hashlib
import json
import os
import re
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import urllib.request

PROXY_PORT = 4000
STRATA_URL = "http://127.0.0.1:8080/v1/chat/completions"
OLLAMA_URL = "http://127.0.0.1:11434/v1/chat/completions"
CLOUD_URL = "https://openrouter.ai/api/v1/chat/completions"
CLOUD_MODEL = os.environ.get("HYBRID_CLOUD_MODEL", "google/gemini-2.0-flash-exp:free")
LOCAL_MODEL = os.environ.get("HYBRID_LOCAL_MODEL", "qwen3.8-flash-next-coder-iq1_m")

SENSITIVE_RE = re.compile(r"(senha|password|secret|token|cpf|cnpj|contrato|confidencial|\.env|balanco)", re.IGNORECASE)
LIGHT_TASK_RE = re.compile(r"\b(grep|find|list|summarize|resuma|traduz|translate|format|lint|typo|docstring|comment|rename|boilerplate)\b", re.IGNORECASE)
HEAVY_TASK_RE = re.compile(r"\b(architect|arquitetura|refactor|refator|debug|plan|planej|design|security|audit|optimize|otimiz|algorithm)\b", re.IGNORECASE)

STATE_LOCK = threading.Lock()
RESPONSE_CACHE = {}
STATS = {
    "version": "3.0.0",
    "route_mode": "AUTO",
    "max_cloud_bytes": 15360,
    "requests_total": 0,
    "local_routed": 0,
    "cloud_routed": 0,
    "cache_hits": 0,
    "tokens_saved": 0,
    "bytes_filtered": 0,
    "usd_saved": 0.0,
    "last_route": "IDLE"
}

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
        "X-Title": "OpenCode Hybrid Universal Proxy v3.0"
    }
    req = urllib.request.Request(target_url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status, resp.read()

def classify_prompt(full_text, raw_len, max_bytes):
    if SENSITIVE_RE.search(full_text) or raw_len > max_bytes:
        return "PRIVACY_OR_LARGE"
    if len(full_text) < 1200 and LIGHT_TASK_RE.search(full_text) and not HEAVY_TASK_RE.search(full_text):
        return "LIGHT_LOCAL"
    return "CLOUD_ARCHITECT"

class HybridProxyHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        if self.path.endswith("/models"):
            body = json.dumps({
                "object": "list",
                "data": [{"id": "hybrid-auto-v3", "object": "model", "owned_by": "opencode-hybrid-windows"}]
            }).encode("utf-8")
            return self._reply(200, body)
        if self.path.endswith("/stats"):
            with STATE_LOCK:
                body = json.dumps(STATS).encode("utf-8")
            return self._reply(200, body)
        self._reply(200, b"OpenCode + Strata Universal Hybrid Proxy v3.0.0 ONLINE")

    def do_POST(self):
        if self.path.endswith("/config"):
            length = int(self.headers.get("Content-Length", 0))
            try:
                cfg = json.loads(self.rfile.read(length).decode("utf-8"))
                with STATE_LOCK:
                    if "route_mode" in cfg:
                        STATS["route_mode"] = cfg["route_mode"]
                    if "max_cloud_bytes" in cfg:
                        STATS["max_cloud_bytes"] = int(cfg["max_cloud_bytes"])
                return self._reply(200, b'{"ok":true}')
            except Exception:
                return self._reply(400, b'{"ok":false}')

        t0 = time.time()
        length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(length)
        try:
            payload = json.loads(raw_body.decode("utf-8"))
        except Exception:
            self.send_error(400, "Invalid JSON payload")
            return

        messages = payload.get("messages", [])
        full_text = json.dumps(messages, ensure_ascii=False)
        est_tokens = max(1, len(full_text) // 4)
        cache_key = hashlib.sha256(full_text.encode("utf-8")).hexdigest()

        with STATE_LOCK:
            STATS["requests_total"] += 1
            mode = STATS["route_mode"]
            max_bytes = STATS["max_cloud_bytes"]

        # Cache instantaneo para prompts repetidos (0.00s)
        if not payload.get("stream", False) and cache_key in RESPONSE_CACHE:
            with STATE_LOCK:
                STATS["cache_hits"] += 1
                STATS["tokens_saved"] += est_tokens
                STATS["bytes_filtered"] += len(raw_body)
                STATS["usd_saved"] = round(STATS["tokens_saved"] * 0.000003, 4)
                STATS["last_route"] = "CACHE HIT (0.00s)"
            return self._reply(200, RESPONSE_CACHE[cache_key])

        route_class = classify_prompt(full_text, len(raw_body), max_bytes)
        if mode == "FORCE_LOCAL":
            route_class = "PRIVACY_OR_LARGE"
        elif mode == "FORCE_CLOUD" and not SENSITIVE_RE.search(full_text):
            route_class = "CLOUD_ARCHITECT"

        auth_header = self.headers.get("Authorization", "")
        user_key = auth_header.replace("Bearer ", "").strip() or os.environ.get("OPENROUTER_API_KEY", "")
        strata_up = port_open(8080)
        ollama_up = port_open(11434)

        # 1. Local First (Privacidade, Contexto Grande ou Tarefa Leve)
        if route_class in ("PRIVACY_OR_LARGE", "LIGHT_LOCAL"):
            if strata_up or ollama_up:
                target = STRATA_URL if strata_up else OLLAMA_URL
                payload["model"] = LOCAL_MODEL if strata_up else os.environ.get("OLLAMA_MODEL", "qwen2.5-coder:7b")
                status, resp_bytes = forward_request(target, payload, "strata", 180)
                if status == 200 and not payload.get("stream", False):
                    RESPONSE_CACHE[cache_key] = resp_bytes
                with STATE_LOCK:
                    STATS["local_routed"] += 1
                    STATS["tokens_saved"] += est_tokens
                    STATS["bytes_filtered"] += len(raw_body)
                    STATS["usd_saved"] = round(STATS["tokens_saved"] * 0.000003, 4)
                    STATS["last_route"] = f"{route_class} -> LOCAL ({round(time.time()-t0,1)}s)"
                return self._reply(status, resp_bytes)
            if SENSITIVE_RE.search(full_text):
                err = json.dumps({"error": {"message": "PRIVACY SHIELD BLOCKED: Sensitive prompt requires Local 125B (8080) or Ollama (11434)."}}).encode("utf-8")
                return self._reply(403, err)

        # 2. Cloud Architect com Failover 0.4s
        if user_key and user_key not in ("strata", "ollama", "local"):
            try:
                cloud_payload = dict(payload)
                cloud_payload["model"] = CLOUD_MODEL
                status, resp_bytes = forward_request(CLOUD_URL, cloud_payload, user_key, 25)
                if status == 200 and not payload.get("stream", False):
                    RESPONSE_CACHE[cache_key] = resp_bytes
                with STATE_LOCK:
                    STATS["cloud_routed"] += 1
                    STATS["last_route"] = f"CLOUD ({round(time.time()-t0,2)}s)"
                return self._reply(status, resp_bytes)
            except Exception:
                pass

        # 3. Failover Local Automatico
        if strata_up or ollama_up:
            target = STRATA_URL if strata_up else OLLAMA_URL
            payload["model"] = LOCAL_MODEL if strata_up else os.environ.get("OLLAMA_MODEL", "qwen2.5-coder:7b")
            status, resp_bytes = forward_request(target, payload, "strata", 180)
            with STATE_LOCK:
                STATS["local_routed"] += 1
                STATS["tokens_saved"] += est_tokens
                STATS["usd_saved"] = round(STATS["tokens_saved"] * 0.000003, 4)
                STATS["last_route"] = f"FAILOVER -> LOCAL ({round(time.time()-t0,1)}s)"
            return self._reply(status, resp_bytes)

        err = json.dumps({"error": {"message": "No backend available: Start Strata (8080), Ollama (11434) or set OPENROUTER_API_KEY."}}).encode("utf-8")
        return self._reply(503, err)

    def _reply(self, status, body_bytes):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body_bytes)))
        self.end_headers()
        self.wfile.write(body_bytes)

if __name__ == "__main__":
    print(f"⚡ OpenCode + Strata Universal Hybrid Proxy v3.0.0 -> http://127.0.0.1:{PROXY_PORT}/v1")
    ThreadingHTTPServer(("127.0.0.1", PROXY_PORT), HybridProxyHandler).serve_forever()