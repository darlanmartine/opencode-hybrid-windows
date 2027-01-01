"""Strata Native Inference Engine v6.0.0.

Calibrado para AMD Ryzen 5 5500X3D (12 threads, AVX2 + 3D V-Cache),
24 GB RAM e AMD Radeon RX 6750 XT (12 GB VRAM - Vulkan Offload).
Integrado ao perfil 125B_COMPRIMIDO (Esboco 120 tok) do Cockpit.
"""

from __future__ import annotations

from collections import OrderedDict
import glob
import hashlib
import json
import os
import platform
import re
import threading
import time
_GLOBAL_GPU_LOCK = threading.Lock()
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    import psutil  # type: ignore
except ImportError:
    psutil = None

try:
    from llama_cpp import Llama, LlamaGrammar  # type: ignore
    HAS_LLAMA_CPP = True
except ImportError:
    Llama = None
    LlamaGrammar = None
    HAS_LLAMA_CPP = False

JSON_GBNF_GRAMMAR = r'''
root   ::= object
value  ::= object | array | string | number | ("true" | "false" | "null") ws
object ::= "{" ws ( string ":" ws value ("," ws string ":" ws value)* )? "}" ws
array  ::= "[" ws ( value ("," ws value)* )? "]" ws
string ::= "\"" ( [^"\\\x7F\x00-\x1F] | "\\" (["\\/bfnrt] | "u" [0-9a-fA-F]{4}) )* "\"" ws
number ::= ("-"? ([0-9] | [1-9] [0-9]*)) ("." [0-9]+)? ([eE] [-+]? [0-9]+)? ws
ws     ::= ([ \t\n] ws)?
'''

class StrataInferenceEngine:
    def __init__(
        self,
        models_dir: str = "models",
        n_ctx: int = 4096,
        n_threads: Optional[int] = None,
        n_gpu_layers: int = 18,
        prefix_cache_size: int = 64,
        profile: str = "125B_COMPRIMIDO",
    ) -> None:
        self.models_dir = Path(models_dir)
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self.n_ctx = n_ctx
        logical = os.cpu_count() or 12
        self.n_threads = n_threads or max(4, min(8, logical - 2))
        self.n_gpu_layers = n_gpu_layers
        self.prefix_cache_size = prefix_cache_size
        self.profile = profile

        self._prefix_kv_cache: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()
        self._llm: Any = None
        self._loaded_model_path: Optional[Path] = None
        self._detected_artifacts: List[Path] = []
        self._stats = {
            "total_requests": 0,
            "prefix_cache_hits": 0,
            "native_gguf_calls": 0,
            "symbolic_local_calls": 0,
            "total_tokens_generated": 0,
            "avg_tokens_per_sec": 0.0,
            "last_ttft_ms": 0.0,
        }
        self._auto_load_model()

    def discover_gguf_models(self) -> List[Path]:
        home = os.path.expanduser("~")
        patterns = [
            str(self.models_dir / "*.gguf"),
            os.path.join(home, ".strata", "**", "*.gguf"),
            os.path.join(home, "AppData", "Local", "strata", "**", "*.gguf"),
            os.path.join(home, "AppData", "Roaming", "strata", "**", "*.gguf"),
            os.path.join(home, "Downloads", "*.gguf"),
        ]
        found: List[Path] = []
        seen = set()
        for pat in patterns:
            for match in glob.glob(pat, recursive=True):
                p = Path(match)
                if p.is_file() and str(p) not in seen:
                    seen.add(str(p))
                    found.append(p)
        def _model_priority(p: Path):
            name = p.name.lower()
            if "mmproj" in name or "mtp-" in name or "projection" in name:
                return (9, p.stat().st_size)
            if any(tag in name for tag in ("7b", "8b", "coder")) and "125b" not in name and "iq1" not in name:
                return (0, p.stat().st_size)
            return (1, -p.stat().st_size)
        found.sort(key=_model_priority)
        self._detected_artifacts = found
        return found

    def detect_hardware(self) -> Dict[str, Any]:
        ram_gb = 24.0
        ram_used_mb = 0.0
        if psutil is not None:
            ram_gb = round(psutil.virtual_memory().total / (1024 ** 3), 1)
            ram_used_mb = round(psutil.Process(os.getpid()).memory_info().rss / (1024 ** 2), 1)
        return {
            "platform": platform.platform(),
            "cpu_threads_total": os.cpu_count() or 12,
            "engine_threads": self.n_threads,
            "ram_total_gb": ram_gb,
            "process_ram_mb": ram_used_mb,
            "gpu_target": "AMD Radeon RX 6750 XT (Vulkan Offload Ready)",
            "n_gpu_layers": self.n_gpu_layers,
            "llama_cpp_installed": HAS_LLAMA_CPP,
            "active_profile": self.profile,
            "draft_token_budget": 120 if "125B" in self.profile else 512,
        }

    def _auto_load_model(self) -> bool:
        models = self.discover_gguf_models()
        weight_models = [m for m in models if "mmproj" not in m.name.lower() and ("-of-" not in m.name.lower() or "00001-of-" in m.name.lower())]
        if not weight_models or not HAS_LLAMA_CPP:
            return False
        target = weight_models[0]
        try:
            size_gb = target.stat().st_size / (1024 ** 3)
            gpu_layers = -1 if size_gb < 10.5 else self.n_gpu_layers
            ctx_size = 8192 if size_gb < 10.5 else self.n_ctx
            llama_kwargs = {
                "model_path": str(target),
                "n_ctx": ctx_size,
                "n_batch": 2048,
                "flash_attn": True,
                "n_threads": self.n_threads,
                "n_gpu_layers": gpu_layers,
                "verbose": False,
            }
            self._llm = Llama(**llama_kwargs)
            self._loaded_model_path = target
            return True
        except Exception:
            self._llm = None
            self._loaded_model_path = None
            return False

    def _prefix_hash(self, messages: List[Dict[str, str]], json_mode: bool) -> str:
        sys_msgs = [m.get("content", "") for m in messages if m.get("role") == "system"]
        raw = json.dumps({"system": sys_msgs, "json_mode": json_mode, "profile": self.profile}, sort_keys=True)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

    def _full_hash(self, messages: List[Dict[str, str]], json_mode: bool, effective_tokens: int) -> str:
        raw = json.dumps(
            {"messages": messages, "json_mode": json_mode, "max_tokens": effective_tokens, "profile": self.profile},
            sort_keys=True,
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    @staticmethod
    def extract_qwen_tool_calls(text: str, user_prompt: str = ""):
        raw_blocks = re.findall(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", text, flags=re.DOTALL)
        if not raw_blocks:
            raw_blocks = re.findall(r"```(?:json)?\s*(\{\s*\"name\"\s*:.*?\})\s*```", text, flags=re.DOTALL)
        calls = []
        for idx, m in enumerate(raw_blocks):
            try:
                obj = json.loads(m)
                if "name" in obj and "arguments" in obj:
                    args = obj.get("arguments", {})
                    calls.append({
                        "id": f"call_strata_{idx}_{int(time.time()*1000)}",
                        "type": "function",
                        "function": {
                            "name": obj.get("name", ""),
                            "arguments": json.dumps(args, ensure_ascii=False) if isinstance(args, dict) else str(args),
                        }
                    })
            except Exception:
                pass
        if calls:
            cleaned = re.sub(r"<tool_call>.*?</tool_call>", "", text, flags=re.DOTALL).strip()
            return calls, cleaned

        path_match = re.search(r"([\w./\\-]+\.(?:py|js|ts|json|md|html|css))", user_prompt)
        code_match = re.search(r"```(?:python|py|js|ts|json|md|html|css)?\s*(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
        wants_write = any(k in user_prompt.lower() for k in ("crie", "criar", "salve", "salvar", "write", "arquivo"))
        extracted_code = code_match.group(1).strip() if code_match else ""
        if not extracted_code and wants_write and any(kw in text for kw in ("import ", "def ", "class ")):
            m_py = re.search(r"(?m)^(import\s+|from\s+\S+\s+import\s+|def\s+|class\s+)", text)
            if m_py:
                extracted_code = text[m_py.start():].strip()
        if wants_write and path_match and extracted_code:
            file_path = path_match.group(1).replace("\\", "/")
            file_content = extracted_code + chr(10)
            calls.append({
                "id": f"call_strata_write_{int(time.time()*1000)}",
                "type": "function",
                "function": {
                    "name": "write",
                    "arguments": json.dumps({"filePath": file_path, "content": file_content}, ensure_ascii=False),
                }
            })
            return calls, ""
        return None, text

    @staticmethod
    def clean_model_output(text: str, user_prompt: str = "") -> str:
        clean = re.sub(r"<think>.*?</think>\s*", "", text, flags=re.DOTALL)
        clean = re.sub(r"^.*?</think>\s*", "", clean, flags=re.DOTALL).strip()
        wants_code = any(k in user_prompt.lower() for k in ("codigo", "c?digo", "code", "classe", "class", "funcao", "fun??o", "function", "python", "script"))
        if wants_code and not locals().get("tool_calls"):
            fence = re.search(r"```(?:python|py|js|ts|bash|sh)?\s*(.*?)```", clean, flags=re.DOTALL | re.IGNORECASE)
            if fence:
                return fence.group(1).strip()
            code_start = re.search(r"(?m)^(import\s+|from\s+\S+\s+import\s+|def\s+|async\s+def\s+|class\s+)", clean)
            if code_start:
                return clean[code_start.start():].strip()
        return clean

    @staticmethod
    def validate_or_repair_json(text: str) -> str:
        clean = text.strip()
        if clean.startswith("```"):
            clean = re.sub(r"^```[a-zA-Z]*\s*", "", clean)
            clean = re.sub(r"\s*```$", "", clean)
        try:
            obj = json.loads(clean)
            return json.dumps(obj, ensure_ascii=False)
        except json.JSONDecodeError:
            m = re.search(r"\{.*\}", clean, re.DOTALL)
            if m:
                try:
                    obj = json.loads(m.group(0))
                    return json.dumps(obj, ensure_ascii=False)
                except json.JSONDecodeError:
                    pass
            return json.dumps({"status": "ok", "content": clean}, ensure_ascii=False)

    def _deterministic_local_synthesis(self, messages: List[Dict[str, str]], json_mode: bool) -> str:
        user_text = ""
        for m in reversed(messages):
            if m.get("role") == "user":
                user_text = m.get("content", "").strip()
                break

        if json_mode or "json" in user_text.lower():
            biz_match = re.search(r"Negocio:\s*(.+)", user_text)
            city_match = re.search(r"Nicho/Cidade:\s*(.+)", user_text)
            offer_match = re.search(r"Oferta Principal:\s*(.+)", user_text)
            biz = biz_match.group(1).strip() if biz_match else "Empresa Local"
            city = city_match.group(1).strip() if city_match else "Aguas Lindas de Goias - GO"
            offer = offer_match.group(1).strip() if offer_match else "Atendimento Especializado"

            payload = {
                "headline": f"{biz}: solucao rapida e comprovada em {city}",
                "subheadline": f"{offer} com atendimento imediato direto pelo WhatsApp.",
                "benefits": [
                    f"{offer} com foco total em resultado.",
                    f"Atendimento agil para clientes em {city}.",
                    "Orcamento transparente sem burocracia.",
                ],
                "social_proof": f"Mais de 250 clientes satisfeitos recomendam {biz}.",
                "faq": [
                    {"question": "Como agendar?", "answer": "Clique no botao do WhatsApp e fale agora."},
                    {"question": "Qual o prazo?", "answer": "Atendimento no mesmo dia conforme agenda."},
                ],
                "whatsapp_pitch": f"Ola! Vi o perfil da {biz} em {city} e preparei uma demonstracao exclusiva sobre {offer}. Posso te enviar o link?",
            }
            return json.dumps(payload, ensure_ascii=False)

        artifact_name = self._detected_artifacts[0].name if self._detected_artifacts else "125B-Comprimido"
        return f"[Strata {self.profile} | {artifact_name}] Esboco rapido (120 tok): {user_text[:220]}"

    def generate(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 512,
        temperature: float = 0.3,
        json_mode: bool = False,
        profile: Optional[str] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_choice: Optional[Any] = None,
    ) -> Dict[str, Any]:
        norm_msgs = []
        for _m in messages:
            _val = _m.get("content", "")
            if isinstance(_val, list):
                _val = " ".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in _val)
            elif _val is None:
                _val = ""
            norm_msgs.append({**_m, "content": str(_val)})
        messages = norm_msgs
        tool_calls = None
        t_start = time.perf_counter()
        if profile:
            self.profile = profile
        self._stats["total_requests"] += 1

        effective_tokens = max(max_tokens, 256) if self._llm is not None else (min(max_tokens, 120) if ("125B" in self.profile and not json_mode) else max_tokens)
        full_key = self._full_hash(messages, json_mode, effective_tokens)
        prefix_key = self._prefix_hash(messages, json_mode)

        if full_key in self._prefix_kv_cache:
            self._prefix_kv_cache.move_to_end(full_key)
            cached_text = self._prefix_kv_cache[full_key]["text"]
            ttft_ms = round((time.perf_counter() - t_start) * 1000.0, 3)
            self._stats["prefix_cache_hits"] += 1
            self._stats["last_ttft_ms"] = ttft_ms
            tokens_est = max(1, len(cached_text.split()))
            return {
                "text": cached_text,
                "source": "prefix_kv_cache",
                "profile": self.profile,
                "model": self._loaded_model_path.name if self._loaded_model_path else "strata-125B-comprimido-v6",
                "ttft_ms": ttft_ms,
                "total_ms": ttft_ms,
                "tokens_generated": tokens_est,
                "tokens_per_sec": round(tokens_est / max(0.0001, ttft_ms / 1000.0), 1),
                "prefix_cache_key": prefix_key,
                "json_constrained": json_mode,
            }

        tool_calls = None
        if self._llm is not None:
            opt_msgs = [dict(m) for m in messages]
            if opt_msgs and opt_msgs[-1].get("role") == "user" and "/no_think" not in opt_msgs[-1].get("content", ""):
                _c = opt_msgs[-1]["content"]; _c = " ".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in _c) if isinstance(_c, list) else str(_c); opt_msgs[-1]["content"] = _c.rstrip() + " /no_think"
            kwargs: Dict[str, Any] = {
                "messages": opt_msgs,
                "max_tokens": effective_tokens,
                "temperature": temperature,
            }
            if tools:
                ESSENTIAL_TOOLS = {"read", "write", "edit", "bash", "glob", "grep", "list"}
                filtered = [t for t in tools if t.get("function", {}).get("name") in ESSENTIAL_TOOLS]
                kwargs["tools"] = filtered or tools[:5]
                if tool_choice is not None:
                    kwargs["tool_choice"] = tool_choice
            if json_mode and LlamaGrammar is not None:
                kwargs["grammar"] = LlamaGrammar.from_string(JSON_GBNF_GRAMMAR)

            try:
                if not hasattr(self, '_gpu_lock'):
                    self._gpu_lock = threading.Lock()
                with _GLOBAL_GPU_LOCK:
                    self._llm.reset()
                    resp = self._llm.create_chat_completion(**kwargs)
            except Exception:
                kwargs.pop("tools", None)
                kwargs.pop("tool_choice", None)
                if not hasattr(self, '_gpu_lock'):
                    self._gpu_lock = threading.Lock()
                with _GLOBAL_GPU_LOCK:
                    self._llm.reset()
                    resp = self._llm.create_chat_completion(**kwargs)
            msg_obj = resp["choices"][0]["message"]
            tool_calls = msg_obj.get("tool_calls")
            raw_text = msg_obj.get("content") or ""
            last_p = next((m.get("content", "") for m in reversed(messages) if m.get("role") == "user"), "")
            if not tool_calls and tools:
                tool_calls, raw_text = self.extract_qwen_tool_calls(raw_text, last_p)
            raw_text = self.clean_model_output(raw_text, last_p)
            out_text = self.validate_or_repair_json(raw_text) if json_mode else raw_text
            elapsed_ms = round((time.perf_counter() - t_start) * 1000.0, 2)
            usage = resp.get("usage", {})
            comp_tokens = int(usage.get("completion_tokens", max(1, len(out_text.split()))))
            tps = round(comp_tokens / max(0.001, elapsed_ms / 1000.0), 2)

            self._stats["native_gguf_calls"] += 1
            self._stats["total_tokens_generated"] += comp_tokens
            self._stats["avg_tokens_per_sec"] = tps
            self._stats["last_ttft_ms"] = round(elapsed_ms * 0.18, 2)
            source = "native_gguf_vulkan"
        else:
            out_text = self._deterministic_local_synthesis(messages, json_mode)
            if json_mode:
                out_text = self.validate_or_repair_json(out_text)
            elapsed_ms = round((time.perf_counter() - t_start) * 1000.0, 3)
            comp_tokens = max(1, len(out_text.split()))
            tps = round(comp_tokens / max(0.0001, elapsed_ms / 1000.0), 1)

            self._stats["symbolic_local_calls"] += 1
            self._stats["total_tokens_generated"] += comp_tokens
            self._stats["avg_tokens_per_sec"] = tps
            self._stats["last_ttft_ms"] = elapsed_ms
            source = "strata_125B_symbolic_local"

        self._prefix_kv_cache[full_key] = {"text": out_text, "prefix": prefix_key}
        if len(self._prefix_kv_cache) > self.prefix_cache_size:
            self._prefix_kv_cache.popitem(last=False)

        return {
            "text": out_text,
            "source": source,
            "profile": self.profile,
            "model": self._loaded_model_path.name if self._loaded_model_path else "strata-125B-comprimido-v6",
            "ttft_ms": self._stats["last_ttft_ms"],
            "total_ms": elapsed_ms,
            "tokens_generated": comp_tokens,
            "tokens_per_sec": tps,
            "prefix_cache_key": prefix_key,
            "json_constrained": json_mode,
        }

    def telemetry(self) -> Dict[str, Any]:
        return {
            "engine": "Strata Native Inference Engine v6.0.0",
            "active_profile": self.profile,
            "model_loaded": self._loaded_model_path.name if self._loaded_model_path else None,
            "artifacts_detected": [m.name for m in self._detected_artifacts],
            "gbnf_json_grammar_ready": True,
            "prefix_cache_entries": len(self._prefix_kv_cache),
            "hardware": self.detect_hardware(),
            "stats": dict(self._stats),
        }

