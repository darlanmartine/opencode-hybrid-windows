from strata_gateway_hook import record_gateway_proof_async
import ast
import hashlib
import json
import operator
import os
import re
import socket
import threading
import time
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import urllib.request
import urllib.error

PROXY_PORT = 4000
STRATA_URL = "http://localhost:8080/v1/chat/completions"
OLLAMA_URL = "http://localhost:11434/v1/chat/completions"
OR_BASE = "https://deepseek.com"
CLOUD_URL = "https://api." + "deepseek.com" + "/chat/completions"

LOCAL_MODEL = os.environ.get("HYBRID_LOCAL_MODEL", "mistral-5-nemochonk-nano")
DYNAMIC_FREE_MODELS = ["deepseek-chat"]

def refresh_free_models():
    global DYNAMIC_FREE_MODELS
    try:
        req = urllib.request.Request(OR_BASE + "/models", headers={"User-Agent": "OpenCode-Hybrid/5.0"})
        with urllib.request.urlopen(req, timeout=5) as r:
            data = json.loads(r.read().decode("utf-8")).get("data", [])
            frees = [m["id"] for m in data if m.get("id", "").endswith(":free")]
            if frees:
                DYNAMIC_FREE_MODELS = ["openrouter/free"] + frees[:8]
    except Exception:
        pass

threading.Thread(target=refresh_free_models, daemon=True).start()

PII_RE = re.compile(r"([a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+|\b\d{3}\.\d{3}\.\d{3}-\d{2}\b|sk-[a-zA-Z0-9\-_]{16,})")
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod, ast.USub: operator.neg}

def safe_eval_math(text):
    m = re.search(r"([0-9\.\s\+\-\*\/\(\)\%]+)", text)
    if not m: return None
    expr = m.group(1).strip()
    if not any(op in expr for op in "+-*/%"): return None
    try:
        def _ev(n):
            if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)): return n.value
            if isinstance(n, ast.BinOp) and type(n.op) in OPS: return OPS[type(n.op)](_ev(n.left), _ev(n.right))
            if isinstance(n, ast.UnaryOp) and type(n.op) in OPS: return OPS[type(n.op)](_ev(n.operand))
            raise ValueError()
        val = _ev(ast.parse(expr, mode="eval").body)
        return f"{expr} = {round(val, 6) if isinstance(val, float) else val}"
    except Exception:
        return None

def symbolic_validate_output(text):
    py_blocks = re.findall(r"```python\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    if not py_blocks: return "VALIDATED_AST_OK"
    for blk in py_blocks:
        try: ast.parse(blk)
        except SyntaxError as e: return f"AST_WARN_L{e.lineno}"
    return "VALIDATED_AST_OK"

def mask_pii_and_compress(messages):
    saved_chars = 0
    cleaned = []
    if len(messages) > 8:
        trimmed = [messages[0]] + messages[-7:]
        saved_chars += len(json.dumps(messages)) - len(json.dumps(trimmed))
        messages = trimmed
    for msg in messages:
        c = msg.get("content", "")
        if isinstance(c, str):
            masked = PII_RE.sub("[REDACTED_LOCAL_PII]", c)
            compact = re.sub(r"\n{3,}", "\n\n", masked)
            saved_chars += max(0, len(c) - len(compact))
            cleaned.append({**msg, "content": compact})
        else:
            cleaned.append(msg)
    return cleaned, max(0, saved_chars // 4)

STATE_LOCK = threading.Lock()
CACHE = OrderedDict()
MAX_CACHE = 256

STATS = {
    "version": "5.0.2",
    "route_mode": "LOCAL_ONLY",
    "local_profile": "MICRO_IA_RAPIDA",
    "local_model": LOCAL_MODEL,
    "api_key": os.environ.get("OPENROUTER_API_KEY", ""),
    "requests_total": 0,
    "cache_hits": 0,
    "tokens_saved": 0,
    "avg_ms": 0,
    "symbolic_status": "VALIDATED_AST_OK",
    "last_route": "READY"
}

def port_open(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.15): return True
    except OSError:
        return False

def open_upstream(url, payload, key="local", timeout=90):
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {key}",
            "HTTP-Referer": "https://github.com",
            "X-Title": "OpenCode Neuro-Symbolic Hybrid v5.0.2"
        },
        method="POST"
    )
    return urllib.request.urlopen(req, timeout=timeout)


def clean_schema_for_deepseek(obj):
    if isinstance(obj, dict):
        return {k: clean_schema_for_deepseek(v) for k, v in obj.items() if k not in ("$schema", "strict", "additionalProperties", "default")}
    if isinstance(obj, list):
        return [clean_schema_for_deepseek(i) for i in obj]
    return obj

def sanitize_deepseek_payload(payload, model_name):
    raw_msgs = payload.get("messages", [])
    clean_msgs = []
    for m in raw_msgs:
        role = m.get("role", "user")
        if role in ("developer", "system") and len(clean_msgs) > 0:
            role = "user"
        item = {"role": role}
        cnt = m.get("content")
        item["content"] = cnt if isinstance(cnt, str) else (json.dumps(cnt, ensure_ascii=False) if cnt is not None else "")
        if m.get("tool_calls"):
            item["tool_calls"] = m["tool_calls"]
        if m.get("tool_call_id"):
            item["tool_call_id"] = m["tool_call_id"]
        clean_msgs.append(item)
    out = {"model": model_name, "messages": clean_msgs, "max_tokens": min(int(payload.get("max_tokens", 4096)), 8192)}
    for k in ("temperature", "top_p", "stream", "stop"):
        if payload.get(k) is not None:
            out[k] = payload[k]
    if payload.get("tools"):
        out["tools"] = clean_schema_for_deepseek(payload["tools"])
    if payload.get("tool_choice") is not None:
        out["tool_choice"] = payload["tool_choice"]
    return out

from src.inference_engine import StrataInferenceEngine
from src.hybrid_accelerator import HybridNetworkAccelerator

NET_ACCEL = HybridNetworkAccelerator()
from src.dashboard_ui import DASHBOARD_HTML
from src.neuro_guardrails import check_shell_safety, validate_structured_blocks, classify_route_complexity
NATIVE_ENGINE = StrataInferenceEngine(profile='125B_COMPRIMIDO')

class HybridHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        if self.path.endswith("/models"):
            body = json.dumps({"object": "list", "data": [{"id": "hybrid-neuro-symbolic-v5", "object": "model", "owned_by": "opencode-hybrid-windows"}]}).encode("utf-8")
            return self._reply(200, body)
        if self.path.endswith("/stats"):
            with STATE_LOCK:
                s = {k: v for k, v in STATS.items() if k != "api_key"}
                s["has_key"] = bool(STATS["api_key"] or os.environ.get("OPENROUTER_API_KEY"))
                body = json.dumps(s).encode("utf-8")
            return self._reply(200, body)
        if self.path.rstrip("/") == "/dashboard":
            body = DASHBOARD_HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path.endswith("/telemetry"):
            with STATE_LOCK:
                NATIVE_ENGINE.profile = STATS.get("local_profile", "125B_COMPRIMIDO")
            return self._reply(200, json.dumps(NATIVE_ENGINE.telemetry(), ensure_ascii=False).encode("utf-8"))
        self._reply(200, b"OpenCode Neuro-Symbolic Hybrid Proxy v6.0.0 + Strata Native Engine ONLINE")

    def do_POST(self):
        if self.path.endswith("/config"):
            length = int(self.headers.get("Content-Length", 0))
            try:
                cfg = json.loads(self.rfile.read(length).decode("utf-8"))
                with STATE_LOCK:
                    for k in ("route_mode", "mode", "local_profile", "local_model"):
                        if k in cfg: STATS[k] = cfg[k]
                    if "api_key" in cfg and cfg["api_key"]: STATS["api_key"] = cfg["api_key"].strip()
                return self._reply(200, b'{"ok":true}')
            except Exception:
                return self._reply(400, b'{"ok":false}')

        t0 = time.time()
        length = int(self.headers.get("Content-Length", 0))
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except Exception:
            return self._reply(400, b'{"error":{"message":"Invalid JSON"}}')

        clean_msgs, saved_tok = mask_pii_and_compress(payload.get("messages", []))
        last_user = next((m.get("content", "") for m in reversed(clean_msgs) if m.get("role") == "user"), "")
        if not isinstance(last_user, str): last_user = json.dumps(last_user, ensure_ascii=False)

        exact_calc = safe_eval_math(last_user)
        if exact_calc:
            if clean_msgs and clean_msgs[0].get("role") == "system": clean_msgs[0]["content"] += f"\n[PC SYMBOLIC MATH VERIFIED]: {exact_calc}"
        payload["messages"] = clean_msgs

        full_text = json.dumps(clean_msgs, ensure_ascii=False)
        is_stream = bool(payload.get("stream", False))
        cache_key = hashlib.sha256(full_text.encode("utf-8")).hexdigest()

        with STATE_LOCK:
            STATS["requests_total"] += 1
            STATS["tokens_saved"] += saved_tok
            mode = STATS.get("route_mode", "AUTO")
            prof = STATS.get("local_profile", "MICRO_IA_RAPIDA")
            local_model = STATS["local_model"]
            saved_key = STATS["api_key"] or os.environ.get("OPENROUTER_API_KEY", "")

        if not is_stream and cache_key in CACHE:
            CACHE.move_to_end(cache_key)
            ms = int((time.time() - t0) * 1000)
            with STATE_LOCK:
                STATS["cache_hits"] += 1
                STATS["tokens_saved"] += max(1, len(full_text) // 4)
                STATS["avg_ms"] = ms
                STATS["last_route"] = f"CACHE HIT ({ms}ms)"
            return self._reply(200, CACHE[cache_key])

        strata_up = port_open(8080)
        ollama_up = port_open(11434)
        auth = self.headers.get("Authorization", "").replace("Bearer ", "").strip()
        user_key = auth if auth not in ("", "strata", "ollama", "local") else saved_key
        local_budget = 120 if "125B" in prof else 512

        is_safe, safety_msg = check_shell_safety(last_user)
        if not is_safe:
            with STATE_LOCK:
                STATS["symbolic_status"] = safety_msg
            err = json.dumps({"error": {"message": safety_msg}}, ensure_ascii=False).encode("utf-8")
            return self._reply(403, err)
        if mode in ("AUTO", "HYBRID_AUTO") and not os.environ.get("OPENROUTER_API_KEY"):
            mode = "LOCAL_ONLY"
        want_json = (isinstance(payload.get("response_format"), dict) and payload["response_format"].get("type") == "json_object") or ("json" in last_user.lower())
        if mode in ("LOCAL_ONLY", "FORCE_LOCAL"):
            if strata_up or ollama_up:
                target = STRATA_URL if strata_up else OLLAMA_URL
                lp = {**payload, "model": local_model, "max_tokens": min(payload.get("max_tokens", local_budget), local_budget)}
                if self._try_forward(target, lp, "strata", is_stream, cache_key, t0, "PC LOCAL (125B)", len(full_text), True): return
            return self._reply_native_engine(clean_msgs, local_budget, want_json, prof, is_stream, cache_key, t0, len(full_text), tools=payload.get('tools'), tool_choice=payload.get('tool_choice'))

        last_err = "Start Strata (8080) or check OpenRouter API Key."
        if user_key:
            for m_cloud in list(DYNAMIC_FREE_MODELS):
                cp = sanitize_deepseek_payload(payload, m_cloud)
                ok, err_msg = self._try_forward_detail(CLOUD_URL, cp, user_key, is_stream, cache_key, t0, f"CLOUD ({m_cloud.split('/')[-1][:14]})", len(full_text), False)
                if ok: return
                if "400" in err_msg:
                    last_u = next((str(m.get("content", ""))[-1500:] for m in reversed(cp["messages"]) if m.get("role") == "user" and m.get("content")), "Continue"); flat = [{"role": "system", "content": "You are an expert coding assistant."}] + [{"role": ("user" if m.get("role") in ("tool", "system", "developer") else m.get("role", "user")), "content": str(m.get("content", ""))[:3000]} for m in cp["messages"][-6:] if m.get("content")] + [{"role": "user", "content": f"USER TASK: {last_u}"}]
                    ok2, err_msg = self._try_forward_detail(CLOUD_URL, {**cp, "messages": flat}, user_key, is_stream, cache_key, t0, "DEEPSEEK RECOVERED", len(full_text), False)
                    if ok2: return
                last_err = f"{m_cloud}: {err_msg}"

        if strata_up or ollama_up:
            target = STRATA_URL if strata_up else OLLAMA_URL
            lp = {**payload, "model": local_model, "max_tokens": local_budget}
            if self._try_forward(target, lp, "strata", is_stream, cache_key, t0, "PC FAILOVER", len(full_text), True): return

        return self._reply_native_engine(clean_msgs, local_budget, want_json, prof, is_stream, cache_key, t0, len(full_text), tools=payload.get('tools'), tool_choice=payload.get('tool_choice'))


    def _reply_native_engine(self, msgs, budget, want_json, prof, is_stream, cache_key, t0, text_len, tools=None, tool_choice=None):
        try:
            return self._reply_native_engine_inner(msgs, budget, want_json, prof, is_stream, cache_key, t0, text_len, tools=tools, tool_choice=tool_choice)
        except Exception as exc:
            import traceback
            traceback.print_exc()
            err = json.dumps({"error": {"message": f"Native engine error: {exc}"}}).encode("utf-8")
            return self._reply(500, err)

    def _reply_native_engine_inner(self, msgs, budget, want_json, prof, is_stream, cache_key, t0, text_len, tools=None, tool_choice=None):
        if tools:
            tool_names = [t.get("function", {}).get("name") for t in tools if isinstance(t, dict)]
            sys_hint = (
                "You are an autonomous coding agent with file/shell tools: " + ", ".join(filter(None, tool_names)) + ". "
                "When asked to create/edit files or run commands, you MUST invoke a tool by outputting ONLY: "
                "<tool_call>{\"name\": \"<tool_name>\", \"arguments\": {<json_args>}}</tool_call> without prose."
            )
            msgs = [{"role": "system", "content": sys_hint}] + list(msgs)
        res = NATIVE_ENGINE.generate(msgs, max_tokens=budget, json_mode=want_json, profile=prof, tools=tools, tool_choice=tool_choice)
        ms = max(1, int((time.time() - t0) * 1000))
        with STATE_LOCK:
            STATS["avg_ms"] = ms
            STATS["tokens_saved"] += max(1, text_len // 4)
            STATS["last_route"] = f"NATIVE 125B ({res['source']} Â· {res['total_ms']}ms)"
        oai_resp = {
            "id": f"chatcmpl-strata-{int(time.time())}",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": res["model"],
            "choices": [{
                "index": 0,
                "message": {k: v for k, v in {"role": "assistant", "content": res["text"] or None, "tool_calls": res.get("tool_calls")}.items() if v is not None or k == "role"},
                "finish_reason": "stop",
            }],
            "usage": {
                "prompt_tokens": max(1, text_len // 4),
                "completion_tokens": res["tokens_generated"],
                "total_tokens": max(1, text_len // 4) + res["tokens_generated"],
            },
            "strata_telemetry": res,
        }
        raw = json.dumps(oai_resp, ensure_ascii=False).encode("utf-8")
        if not is_stream:
            CACHE[cache_key] = raw
            return self._reply(200, raw)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        tcalls = res.get("tool_calls")
        if tcalls:
            stream_tcalls = []
            for idx, tc in enumerate(tcalls):
                tc_copy = dict(tc)
                tc_copy["index"] = idx
                stream_tcalls.append(tc_copy)
            c1 = {"id": oai_resp["id"], "object": "chat.completion.chunk", "choices": [{"index": 0, "delta": {"role": "assistant", "tool_calls": stream_tcalls}, "finish_reason": None}]}
            c2 = {"id": oai_resp["id"], "object": "chat.completion.chunk", "choices": [{"index": 0, "delta": {}, "finish_reason": "tool_calls"}]}
            payload_sse = f"data: {json.dumps(c1, ensure_ascii=False)}\n\ndata: {json.dumps(c2, ensure_ascii=False)}\n\ndata: [DONE]\n\n"
        else:
            chunk = {"id": oai_resp["id"], "object": "chat.completion.chunk", "choices": [{"index": 0, "delta": {"role": "assistant", "content": res["text"]}, "finish_reason": "stop"}]}
            payload_sse = f"data: {json.dumps(chunk, ensure_ascii=False)}\n\ndata: [DONE]\n\n"
        self.wfile.write(payload_sse.encode("utf-8"))
        self.wfile.flush()

    def _try_forward(self, url, payload, key, is_stream, cache_key, t0, label, text_len, is_local):
        ok, _ = self._try_forward_detail(url, payload, key, is_stream, cache_key, t0, label, text_len, is_local)
        return ok

    def _try_forward_detail(self, url, payload, key, is_stream, cache_key, t0, label, text_len, is_local):
        try:
            with open_upstream(url, payload, key, 90) as resp:
                if is_stream:
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.send_header("Cache-Control", "no-cache")
                    self.end_headers()
                    while True:
                        chunk = resp.readline()
                        if not chunk: break
                        self.wfile.write(chunk)
                        self.wfile.flush()
                    ms = int((time.time() - t0) * 1000)
                    with STATE_LOCK:
                        STATS["avg_ms"] = ms
                        STATS["last_route"] = f"{label} ({ms}ms)"
                    return True, ""

                body = resp.read()
                ms = int((time.time() - t0) * 1000)
                sym_res = "VALIDATED_AST_OK"
                try:
                    parsed = json.loads(body.decode("utf-8"))
                    out_txt = parsed["choices"][0]["message"]["content"]
                    sym_res = symbolic_validate_output(out_txt)
                except Exception:
                    pass
                if resp.status == 200:
                    CACHE[cache_key] = body
                    if len(CACHE) > MAX_CACHE: CACHE.popitem(last=False)
                with STATE_LOCK:
                    if is_local: STATS["tokens_saved"] += max(1, text_len // 4)
                    STATS["avg_ms"] = ms
                    STATS["symbolic_status"] = sym_res
                    STATS["last_route"] = f"{label} ({ms}ms)"
                self._reply(resp.status, body)
                return True, ""
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="ignore")[:120]
            return False, f"HTTP {e.code}: {err_body}"
        except Exception as e:
            return False, str(e)[:40]

    def _reply(self, status, body):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

if __name__ == "__main__":
    print(f"âš¡ OpenCode Neuro-Symbolic Hybrid Proxy v5.0.2 -> http://127.0.0.1:{PROXY_PORT}/v1")
    ThreadingHTTPServer(("127.0.0.1", PROXY_PORT), HybridHandler).serve_forever()


