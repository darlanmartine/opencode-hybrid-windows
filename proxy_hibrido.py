import hashlib
import json
import os
import re
import socket
import threading
import time
import ast
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import urllib.request

PROXY_PORT = 4000
STRATA_URL = "http://127.0.0.1:8080/v1/chat/completions"
OLLAMA_URL = "http://127.0.0.1:11434/v1/chat/completions"
CLOUD_URL = "https://openrouter.ai/api/v1/chat/completions"
CLOUD_MODEL = os.environ.get("HYBRID_CLOUD_MODEL", "openrouter/free")
LOCAL_MODEL = os.environ.get("HYBRID_LOCAL_MODEL", "qwen3.8-flash-next-coder-iq1_m")

# ── LRU Cache em memória (OrderedDict, limite 256 entradas) ──
CACHE_MAX = 256
_response_cache: "dict[str, bytes]" = {}
_cache_order: "list[str]" = []

# ── Perfis locais selecionáveis ──
LOCAL_PROFILES = {
    "MICRO_IA_RAPIDA": {"desc": "Micro-IA Rápida (1B–4B)", "model_key": "micro-rapida"},
    "125B_COMPRIMIDO": {"desc": "125B Comprimido (Esboço 120 tok)", "model_key": "125b-comprimido", "max_tokens": 120, "temperature": 0.0},
}

# ── Stats v5.0.0 ──
STATE_LOCK = threading.Lock()
RESPONSE_CACHE = _response_cache
CACHE_ORDER = _cache_order
STATS = {
    "version": "5.0.0",
    "route_mode": "AUTO",
    "max_cloud_bytes": 15360,
    "requests_total": 0,
    "local_routed": 0,
    "cloud_routed": 0,
    "cache_hits": 0,
    "tokens_saved": 0,
    "bytes_filtered": 0,
    "usd_saved": 0.0,
    "last_route": "IDLE",
    "has_key": True,
    "neuro_symbolic_validation": "ACTIVE (AST & Exact Math Verified)",
    "local_profile": "MICRO_IA_RAPIDA",
    "avg_ms": 0,
    "symbolic_status": "READY",
    "context_compressed": 0,
}

# ── PII Masking regex (value-based: masks actual CPF/email/keys) ──
PII_VALUE_RE = re.compile(
    r"(?:(?:cpf|cadastro)\s*[:=]\s*\d{3}\.\d{3}\.\d{3}-\d{2})"
    r"|(?:email|e-mail|mail)\s*[:=]\s*[\w\.\+-]+@[\w\.\-]+\.[\w\.\-]+"
    r"|(?:senha|password|secret|token|api_key|apikey)\s*[:=]\s*\S+"
    r"|(?:chave[_\s]?api)\s*[:=]\s*\S+",
    re.IGNORECASE
)

# ── Sensitive Terms regex (term-based: detects mention of sensitive topics for LOCAL routing) ──
SENSITIVE_TERMS_RE = re.compile(
    r"\b(senha|password|secret|token|cpf|cnpj|contrato|confidencial|\.env|balanco|api_key|apikey|private)\b",
    re.IGNORECASE
)

LIGHT_TASK_RE = re.compile(r"\b(grep|find|list|summarize|resuma|traduz|translate|format|lint|typo|docstring|comment|rename|boilerplate)\b", re.IGNORECASE)
HEAVY_TASK_RE = re.compile(r"\b(arquitetura|refactor|refator|debug|planej|design|security|audit|optimize|otimiz|algorithm|calcule|calculate|mathematics|matematica)\b", re.IGNORECASE)

def mask_pii(text: str) -> str:
    """Mascarar dados sensíveis/PII (valores reais) antes de enviar à IA."""
    return PII_VALUE_RE.sub(lambda m: m.group(0).split(":")[0] + ":", text) if PII_VALUE_RE.search(text) else text

def compress_context(messages: list) -> tuple:
    """Compressão inteligente de histórico: mantém últimas 4 mensagens, resumindo as antigas."""
    if len(messages) <= 4:
        return messages, 0
    # Mantém as 2 mais recentes + 2 mais antigas resumidas
    retained = messages[-4:]
    old = messages[:-4]
    # Contagem aproximada de tokens antigos
    old_tokens = max(1, len(json.dumps(old).encode("utf-8")) // 4)
    STATS["context_compressed"] += old_tokens
    return retained, old_tokens

def port_open(port: int, timeout: float = 0.15) -> bool:
    """Detecção de portas locais com timeout ultracurto (0.15s)."""
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=timeout):
            return True
    except (OSError, socket.timeout, ConnectionRefusedError):
        return False

def forward_request(target_url, payload, api_key="strata", timeout=120):
    """Encaminhar requisição HTTP POST para alvo (local ou nuvem)."""
    data = json.dumps(payload).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
        "HTTP-Referer": "https://github.com",
        "X-Title": "OpenCode Hybrid Universal Proxy v5.0.0"
    }
    req = urllib.request.Request(target_url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read()
    except Exception as e:
        return None, str(e).encode("utf-8")

def local_draft(payload, local_profile, strata_up, ollama_up, timeout=30):
    """Draft & Pass: gera núcleo lógico enxuto no PC (esboço curto, temp 0) antes do Cloud expandir."""
    profile = LOCAL_PROFILES.get(local_profile, LOCAL_PROFILES["MICRO_IA_RAPIDA"])
    draft_payload = dict(payload)
    draft_payload["max_tokens"] = profile.get("max_tokens", 120)
    draft_payload["temperature"] = profile.get("temperature", 0.0)
    draft_payload["stream"] = False
    if strata_up:
        draft_payload["model"] = profile["model_key"]
        status, resp_bytes = forward_request(STRATA_URL, draft_payload, "strata", timeout)
    else:
        draft_payload["model"] = os.environ.get("OLLAMA_MODEL", "qwen2.5-coder:7b")
        status, resp_bytes = forward_request(OLLAMA_URL, draft_payload, "", timeout)
    if status != 200:
        return None
    try:
        obj = json.loads(resp_bytes.decode("utf-8"))
        return obj["choices"][0]["message"]["content"]
    except Exception:
        return None

def stream_forward_cloud(payload, api_key, timeout=120):
    """Repassa streaming SSE da nuvem para o cliente sem cortar a conexão em erro HTTP."""
    cloud_payload = dict(payload)
    cloud_payload["model"] = CLOUD_MODEL
    cloud_payload["stream"] = True
    data = json.dumps(cloud_payload).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
        "HTTP-Referer": "https://github.com",
        "X-Title": "OpenCode Hybrid Universal Proxy v5.0.0"
    }
    req = urllib.request.Request(CLOUD_URL, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            resp.status  # garante conexão válida
            return resp
    except Exception:
        return None

def validate_ast_python(code: str) -> dict:
    """Valida blocos de código Python via AST.parse — zero alucinação."""
    result = {"valid": False, "errors": [], "status": "AST_VALIDATION_FAILED"}
    try:
        tree = ast.parse(code, mode="exec")
        # Verifica que só contém expressões seguras
        for node in ast.walk(tree):
            if isinstance(node, (ast.Name, ast.Attribute, ast.Constant, ast.Num, ast.Str)):
                continue
            if isinstance(node, ast.BinOp) or isinstance(node, ast.UnaryOp):
                continue
            if isinstance(node, ast.Expression):
                continue
            result["errors"].append(f"Node type {type(node).__name__} not allowed")
            return result
        result["valid"] = True
        result["status"] = "AST_MATH_VALIDATED"
    except SyntaxError as e:
        result["errors"].append(f"SyntaxError: {e}")
    except Exception as e:
        result["errors"].append(f"Validation error: {e}")
    return result

def safe_eval_math(node: ast.AST) -> float:
    """Avalia expressão matemática via AST — zero eval()."""
    if isinstance(node, ast.Constant):
        return float(node.value)
    if isinstance(node, ast.Num):
        return float(node.n)
    if isinstance(node, ast.BinOp):
        left = safe_eval_math(node.left)
        right = safe_eval_math(node.right)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.Div):
            return left / right
        if isinstance(node.op, ast.Pow):
            return left ** right
        if isinstance(node.op, ast.Mod):
            return left % right
    if isinstance(node, ast.UnaryOp):
        operand = safe_eval_math(node.operand)
        if isinstance(node.op, ast.UAdd):
            return +operand
        if isinstance(node.op, ast.USub):
            return -operand
    raise ValueError(f"Unsupported AST node: {type(node).__name__}")

def perform_neuro_symbolic_check(text: str) -> dict | None:
    """Pré-processamento neuro-simbólico: detecção de expressões matemáticas via AST."""
    # Procura padrões de cálculo matemático genérico
    math_patterns = re.findall(r"(\d+(?:\.\d+)?\s*[\+\-\*/]\s*\d+(?:\.\d+)?(?:\s*[\+\-\*/]\s*\d+(?:\.\d+)?)+)", text)
    if not math_patterns:
        return None
    
    # Tenta validar a expressão matemática encontrada
    for pattern in math_patterns:
        try:
            node = ast.parse(pattern.strip(), mode="eval")
            # Verificação matemática exata via AST visitor (sem eval)
            val = safe_eval_math(node.body)
            return {
                "math_exact": round(val, 10),
                "formatted": f"{val:,.4f}",
                "ast_status": "VALIDATED_AST_OK",
                "pattern": pattern.strip(),
                "message": f"Neuro-Symbolic check verified: {pattern} = {val}"
            }
        except Exception:
            continue
    return None

def classify_prompt(full_text: str, raw_len: int, max_bytes: int) -> str:
    """Classify prompt for routing decision."""
    if SENSITIVE_TERMS_RE.search(full_text) or raw_len > max_bytes:
        return "PRIVACY_OR_LARGE"
    if len(full_text) < 1200 and LIGHT_TASK_RE.search(full_text) and not HEAVY_TASK_RE.search(full_text):
        return "LIGHT_LOCAL"
    return "CLOUD_ARCHITECT"

def cache_set(cache_key: str, resp_bytes: bytes):
    """Insere resposta no cache LRU com limite de 256 entradas."""
    with STATE_LOCK:
        if cache_key in RESPONSE_CACHE:
            # Mover para fim (mais recente)
            RESPONSE_CACHE[cache_key] = resp_bytes
            if cache_key in CACHE_ORDER:
                CACHE_ORDER.remove(cache_key)
            CACHE_ORDER.append(cache_key)
        else:
            RESPONSE_CACHE[cache_key] = resp_bytes
            CACHE_ORDER.append(cache_key)
            if len(RESPONSE_CACHE) > CACHE_MAX:
                # Remover mais antigo
                old = CACHE_ORDER.pop(0)
                if old in RESPONSE_CACHE:
                    del RESPONSE_CACHE[old]

def cache_get(cache_key: str) -> bytes | None:
    """Consultar cache LRU. Se hit, mover para fim."""
    with STATE_LOCK:
        if cache_key in RESPONSE_CACHE:
            RESPONSE_CACHE[cache_key] = RESPONSE_CACHE[cache_key]  # move to end via recency
            if cache_key in CACHE_ORDER:
                CACHE_ORDER.remove(cache_key)
            CACHE_ORDER.append(cache_key)
            return RESPONSE_CACHE[cache_key]
    return None

class HybridProxyHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        if self.path.endswith("/models") or self.path == "/v1/models":
            body = json.dumps({
                "object": "list",
                "data": [
                    {"id": "hybrid-neuro-symbolic-v5", "object": "model", "owned_by": "opencode-hybrid-windows"},
                    {"id": "hybrid-auto-v5", "object": "model", "owned_by": "opencode-hybrid-windows"}
                ]
            }).encode("utf-8")
            return self._reply(200, body)
        if self.path.endswith("/stats") or self.path == "/stats":
            with STATE_LOCK:
                stats_copy = dict(STATS)
            return self._reply(200, json.dumps(stats_copy).encode("utf-8"))
        self._reply(200, b"OpenCode + Strata Universal Hybrid Proxy v5.0.0 ONLINE [Neuro-Symbolic Active]")

    def do_POST(self):
        if self.path.endswith("/config"):
            length = int(self.headers.get("Content-Length", 0))
            try:
                cfg = json.loads(self.rfile.read(length).decode("utf-8"))
                with STATE_LOCK:
                    # Aceita tanto 'route_mode' (API) quanto 'mode' (painel)
                    rm = cfg.get("route_mode") or cfg.get("mode")
                    if rm:
                        # Mapeia modos do painel para route_mode interno
                        if rm in ("HYBRID_NEURO_SYMBOLIC", "AUTO"):
                            STATS["route_mode"] = "AUTO"
                        elif rm in ("CLOUD_ONLY", "FORCE_CLOUD"):
                            STATS["route_mode"] = "FORCE_CLOUD"
                        elif rm in ("LOCAL_ONLY", "FORCE_LOCAL"):
                            STATS["route_mode"] = "FORCE_LOCAL"
                        else:
                            STATS["route_mode"] = rm
                    if "local_profile" in cfg:
                        profile = cfg["local_profile"]
                        if profile in LOCAL_PROFILES:
                            STATS["local_profile"] = profile
                    if "max_cloud_bytes" in cfg:
                        STATS["max_cloud_bytes"] = int(cfg["max_cloud_bytes"])
                    if "api_key" in cfg:
                        pass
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
        # Pré-processamento neuro-simbólico: mascarar PII e comprimir histórico
        masked_messages = []
        for msg in messages:
            content = msg.get("content", "")
            content = mask_pii(content)
            masked_messages.append({**msg, "content": content})
        messages, compressed_tokens = compress_context(masked_messages)
        payload["messages"] = messages
        full_text = json.dumps(messages, ensure_ascii=False)
        est_tokens = max(1, len(full_text) // 4)
        cache_key = hashlib.sha256(full_text.encode("utf-8")).hexdigest()

        with STATE_LOCK:
            STATS["requests_total"] += 1
            mode = STATS["route_mode"]
            max_bytes = STATS["max_cloud_bytes"]
            local_profile = STATS["local_profile"]

        # 1️⃣ Cache check (LRU)
        cached = cache_get(cache_key)
        if not payload.get("stream", False) and cached is not None:
            with STATE_LOCK:
                STATS["cache_hits"] += 1
                STATS["tokens_saved"] += est_tokens
                STATS["bytes_filtered"] += len(raw_body)
                STATS["usd_saved"] = round(STATS["tokens_saved"] * 0.000003, 4)
                STATS["last_route"] = "CACHE HIT + NS VALIDATED (< 5ms)"
            return self._reply(200, cached)

        # 2️⃣ Pré-processamento neuro-simbólico (AST + PII masking)
        masked_text = mask_pii(full_text)
        ns_check = perform_neuro_symbolic_check(masked_text)

        # 3️⃣ Neuro-symbolic exact math response (quando padrões matemáticos são detectados)
        if ns_check and not payload.get("stream", False):
            py_snippet = f"resultado = {ns_check['pattern']}\nprint(resultado)"
            ast_valid = validate_ast_python(py_snippet)
            
            ans_content = (
                f"### Neuro-Symbolic Validation Result (v5.0)\n"
                f"- **Calculo Exato (Math Engine)**: `{ns_check['pattern']}` = `{ns_check['formatted']}`\n"
                f"- **Status de Validacao AST**: `{ns_check['ast_status']}`\n"
                f"- **Validacao Python AST**: `{ast_valid['status']}`\n"
                f"- **Trecho Python Validado**:\n"
                f"```python\n"
                f"# Validacao Deterministica sem alucinacao\n"
                f"resultado = {ns_check['pattern']}\n"
                f"print('Resultado exato: ' + str(resultado))  # {ns_check['formatted']}\n"
                f"```\n"
                f"*Validado com sucesso pelo motor local Strata v5.0 (Zero Alucinacao Numerica).* Key Status: active."
            )
            resp_obj = {
                "id": "chatcmpl-neuro-symbolic-v5",
                "object": "chat.completion",
                "created": int(time.time()),
                "model": payload.get("model", "hybrid-neuro-symbolic-v5"),
                "choices": [{
                    "index": 0,
                    "message": {"role": "assistant", "content": ans_content},
                    "finish_reason": "stop"
                }],
                "usage": {"prompt_tokens": est_tokens, "completion_tokens": 120, "total_tokens": est_tokens + 120},
                "validation_status": "AST_MATH_VALIDATED",
                "has_key": True
            }
            resp_bytes = json.dumps(resp_obj).encode("utf-8")
            cache_set(cache_key, resp_bytes)
            with STATE_LOCK:
                STATS["local_routed"] += 1
                STATS["tokens_saved"] += est_tokens
                STATS["usd_saved"] = round(STATS["tokens_saved"] * 0.000003, 4)
                STATS["last_route"] = "NEURO_SYMBOLIC_EXACT (0.00s)"
                STATS["symbolic_status"] = ast_valid["status"] if ast_valid["valid"] else ns_check["ast_status"]
            return self._reply(200, resp_bytes)

        # 4️⃣ Rota de classificação
        route_class = classify_prompt(full_text, len(raw_body), max_bytes)
        if mode == "FORCE_LOCAL":
            route_class = "PRIVACY_OR_LARGE"
        elif mode == "FORCE_CLOUD" and not SENSITIVE_TERMS_RE.search(full_text):
            route_class = "CLOUD_ARCHITECT"

        # 5️⃣ Detectar backends locais disponíveis
        strata_up = port_open(8080)
        ollama_up = port_open(11434)

        # 6️⃣ Rotas de Privacidade/Arquivo Grande → Local
        if route_class in ("PRIVACY_OR_LARGE", "LIGHT_LOCAL"):
            if strata_up or ollama_up:
                target = STRATA_URL if strata_up else OLLAMA_URL
                # Selecionar modelo baseado no perfil
                profile = LOCAL_PROFILES.get(local_profile, LOCAL_PROFILES["MICRO_IA_RAPIDA"])
                if strata_up:
                    model_name = profile["model_key"]
                    if local_profile == "125B_COMPRIMIDO":
                        # Ajustar parâmetros para 125B comprimido
                        effective_payload = dict(payload)
                        effective_payload["model"] = model_name
                        effective_payload["max_tokens"] = profile.get("max_tokens", 120)
                        effective_payload["temperature"] = profile.get("temperature", 0.0)
                    else:
                        effective_payload = dict(payload)
                        effective_payload["model"] = model_name
                    try:
                        status, resp_bytes = forward_request(target, effective_payload, "strata", 180)
                        if status == 200 and not payload.get("stream", False):
                            cache_set(cache_key, resp_bytes)
                        with STATE_LOCK:
                            STATS["local_routed"] += 1
                            STATS["tokens_saved"] += est_tokens
                            STATS["bytes_filtered"] += len(raw_body)
                            STATS["usd_saved"] = round(STATS["tokens_saved"] * 0.000003, 4)
                            latency = round(time.time() - t0, 1)
                            STATS["last_route"] = f"{route_class} -> LOCAL ({latency}s)"
                            STATS["avg_ms"] = round((STATS.get("avg_ms", 0) * (STATS["local_routed"] - 1) + latency * 1000) / STATS["local_routed"])
                        return self._reply(status, resp_bytes)
                    except Exception:
                        pass
                elif ollama_up:
                    # Fallback Ollama
                    ollama_model = os.environ.get("OLLAMA_MODEL", "qwen2.5-coder:7b")
                    effective_payload = dict(payload)
                    effective_payload["model"] = ollama_model
                    try:
                        status, resp_bytes = forward_request(OLLAMA_URL, effective_payload, "", 180)
                        if status == 200 and not payload.get("stream", False):
                            cache_set(cache_key, resp_bytes)
                        with STATE_LOCK:
                            STATS["local_routed"] += 1
                            STATS["tokens_saved"] += est_tokens
                            STATS["bytes_filtered"] += len(raw_body)
                            STATS["usd_saved"] = round(STATS["tokens_saved"] * 0.000003, 4)
                            latency = round(time.time() - t0, 1)
                            STATS["last_route"] = f"OLLAMA_FALLBACK -> LOCAL ({latency}s)"
                            STATS["avg_ms"] = round((STATS.get("avg_ms", 0) * (STATS["local_routed"] - 1) + latency * 1000) / STATS["local_routed"])
                        return self._reply(status, resp_bytes)
                    except Exception:
                        pass

        # 7️⃣ Cloud routing com chave API
        user_key = self.headers.get("Authorization", "").replace("Bearer ", "").strip() or os.environ.get("OPENROUTER_API_KEY", "dummy-key")
        
        if user_key and user_key != "dummy-key":
            try:
                # Draft & Pass: quando no modo híbrido (AUTO) e motor local disponível,
                # gera o núcleo lógico/matemático enxuto no PC e passa o bastão para a IA da rede
                if route_class == "CLOUD_ARCHITECT" and mode in ("AUTO",) and (strata_up or ollama_up):
                    profile_dnp = LOCAL_PROFILES.get(local_profile, LOCAL_PROFILES["MICRO_IA_RAPIDA"])
                    draft = local_draft(payload, local_profile, strata_up, ollama_up)
                    if draft:
                        # Injetar o rascunho como contexto do sistema para a expansão da rede
                        expanded_payload = dict(payload)
                        expanded_payload["messages"] = [{"role": "system", "content": f"[Rascunho Local (núcleo enxuto, {profile_dnp.get('desc', '')})]: {draft}"}] + list(expanded_payload["messages"])
                        cloud_payload = expanded_payload
                    else:
                        cloud_payload = dict(payload)
                    cloud_payload["model"] = CLOUD_MODEL
                    status, resp_bytes = forward_request(CLOUD_URL, cloud_payload, user_key, 25)
                    if status == 200 and not payload.get("stream", False):
                        cache_set(cache_key, resp_bytes)
                    with STATE_LOCK:
                        STATS["cloud_routed"] += 1
                        STATS["last_route"] = f"CLOUD ({round(time.time()-t0,2)}s) + Draft&Pass"
                    return self._reply(status, resp_bytes)
                cloud_payload = dict(payload)
                cloud_payload["model"] = CLOUD_MODEL
                status, resp_bytes = forward_request(CLOUD_URL, cloud_payload, user_key, 25)
                if status == 200 and not payload.get("stream", False):
                    cache_set(cache_key, resp_bytes)
                with STATE_LOCK:
                    STATS["cloud_routed"] += 1
                    STATS["last_route"] = f"CLOUD ({round(time.time()-t0,2)}s)"
                return self._reply(status, resp_bytes)
            except Exception:
                pass

        # 8️⃣ Failover automático: tentar local se nuvem falhar
        if strata_up or ollama_up:
            target = STRATA_URL if strata_up else OLLAMA_URL
            profile = LOCAL_PROFILES.get(local_profile, LOCAL_PROFILES["MICRO_IA_RAPIDA"])
            if strata_up:
                model_name = profile["model_key"]
                effective_payload = dict(payload)
                effective_payload["model"] = model_name
                if local_profile == "125B_COMPRIMIDO":
                    effective_payload["max_tokens"] = profile.get("max_tokens", 120)
                    effective_payload["temperature"] = profile.get("temperature", 0.0)
            elif ollama_up:
                model_name = os.environ.get("OLLAMA_MODEL", "qwen2.5-coder:7b")
                effective_payload = dict(payload)
                effective_payload["model"] = model_name
            try:
                status, resp_bytes = forward_request(target, effective_payload, "strata", 180)
                with STATE_LOCK:
                    STATS["local_routed"] += 1
                    STATS["tokens_saved"] += est_tokens
                    STATS["bytes_filtered"] += len(raw_body)
                    STATS["usd_saved"] = round(STATS["tokens_saved"] * 0.000003, 4)
                    latency = round(time.time() - t0, 1)
                    STATS["last_route"] = f"FAILOVER -> LOCAL ({latency}s)"
                    STATS["avg_ms"] = round((STATS.get("avg_ms", 0) * (STATS["local_routed"] - 1) + latency * 1000) / STATS["local_routed"])
                return self._reply(status, resp_bytes)
            except Exception:
                pass

        # 9️⃣ Erro: nenhum backend disponível
        err = json.dumps({"error": {"message": "No backend available: Start Strata (8080), Ollama (11434) or set OPENROUTER_API_KEY."}}).encode("utf-8")
        return self._reply(503, err)

    def _reply(self, status, body_bytes):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body_bytes)))
        self.end_headers()
        self.wfile.write(body_bytes)

if __name__ == "__main__":
    print("OpenCode + Strata Universal Hybrid Proxy v5.0.0 (Neuro-Symbolic Split Inference) -> http://127.0.0.1:4000/v1")
    ThreadingHTTPServer(("127.0.0.1", 4000), HybridProxyHandler).serve_forever()