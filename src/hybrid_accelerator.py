import concurrent.futures
import http.client
import os
import re
import ssl
import threading
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

PII_PATTERNS = [
    (re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"), "[CPF_REDACTED]"),
    (re.compile(r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b"), "[CNPJ_REDACTED]"),
    (re.compile(r"(?i)(api[_-]?key|secret|password|token)\s*[:=]\s*['\"]?[A-Za-z0-9_\-\.]{12,}['\"]?"), r"\1=[SECRET_REDACTED]"),
    (re.compile(r"sk-[A-Za-z0-9]{20,}"), "[OPENAI_KEY_REDACTED]"),
]

ULTRA_FAST_CLOUD_PROVIDERS = [
    {"name": "cerebras-wafer", "host": "api.cerebras.ai", "path": "/v1/chat/completions", "env_key": "CEREBRAS_API_KEY", "default_model": "llama3.3-70b", "est_tps": 450},
    {"name": "groq-lpu", "host": "groq.com", "path": "/openai/v1/chat/completions", "env_key": "GROQ_API_KEY", "default_model": "llama-3.3-70b-versatile", "est_tps": 300},
    {"name": "openrouter-fast", "host": "openrouter.ai", "path": "/api/v1/chat/completions", "env_key": "OPENROUTER_API_KEY", "default_model": "deepseek/deepseek-chat", "est_tps": 90},
]

class HybridNetworkAccelerator:
    def __init__(self, timeout: float = 20.0, prewarm: bool = False) -> None:
        self.timeout = timeout
        self._pool: Dict[str, http.client.HTTPSConnection] = {}
        self._lock = threading.Lock()
        self._ssl_ctx = ssl.create_default_context()
        self._executor = concurrent.futures.ThreadPoolExecutor(max_workers=4)
        self._metrics = {
            "cloud_calls": 0,
            "local_fast_calls": 0,
            "race_wins_local": 0,
            "race_wins_cloud": 0,
            "secrets_redacted": 0,
            "bytes_saved_compression": 0,
            "last_decision_ms": 0.0,
        }

    def fast_context_compress(self, messages: List[Dict[str, str]]) -> List[Dict[str, str]]:
        compressed: List[Dict[str, str]] = []
        saved = 0
        nl = chr(10)
        for msg in messages:
            raw = msg.get("content", "")
            if isinstance(raw, list):
                raw = " ".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in raw)
            raw = str(raw)
            lines = [line.rstrip() for line in raw.splitlines()]
            joined = nl.join(lines)
            while (nl * 3) in joined:
                joined = joined.replace(nl * 3, nl * 2)
            compact = joined.strip()
            saved += max(0, len(raw) - len(compact))
            compressed.append({**msg, "content": compact})
        self._metrics["bytes_saved_compression"] += saved
        return compressed

    def sanitize_for_cloud(self, messages: List[Dict[str, str]]) -> Tuple[List[Dict[str, str]], int]:
        sanitized: List[Dict[str, str]] = []
        redacted_count = 0
        for msg in messages:
            content = msg.get("content", "")
            for pattern, replacement in PII_PATTERNS:
                content, n = pattern.subn(replacement, content)
                redacted_count += n
            sanitized.append({**msg, "content": content})
        self._metrics["secrets_redacted"] += redacted_count
        return sanitized, redacted_count

    def get_fastest_available_cloud(self) -> Optional[Dict[str, Any]]:
        for prov in ULTRA_FAST_CLOUD_PROVIDERS:
            key = os.environ.get(prov["env_key"], "").strip()
            if key:
                return {**prov, "api_key": key}
        return None

    def get_persistent_conn(self, host: str) -> http.client.HTTPSConnection:
        with self._lock:
            conn = self._pool.get(host)
            if conn is None:
                conn = http.client.HTTPSConnection(host, 443, timeout=self.timeout, context=self._ssl_ctx)
                self._pool[host] = conn
            return conn

    def race_local_and_cloud(
        self,
        local_fn: Callable[[], Dict[str, Any]],
        cloud_fn: Optional[Callable[[], Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        if cloud_fn is None:
            self._metrics["race_wins_local"] += 1
            res = local_fn()
            res["race_winner"] = "LOCAL_GPU_ZERO_COPY"
            return res
        fut_local = self._executor.submit(local_fn)
        fut_cloud = self._executor.submit(cloud_fn)
        done, _ = concurrent.futures.wait([fut_local, fut_cloud], return_when=concurrent.futures.FIRST_COMPLETED)
        first = next(iter(done))
        try:
            res = first.result()
            winner = "LOCAL_GPU_ZERO_COPY" if first is fut_local else "ULTRA_FAST_CLOUD"
            self._metrics["race_wins_local" if first is fut_local else "race_wins_cloud"] += 1
            res["race_winner"] = winner
            return res
        except Exception:
            other = fut_cloud if first is fut_local else fut_local
            res = other.result()
            res["race_winner"] = "FAILOVER_SURVIVOR"
            return res

    def decide_execution_plan(
        self,
        prompt: str,
        vram_gb: float = 12.0,
        has_cloud_key: Optional[bool] = None,
    ) -> Dict[str, Any]:
        t0 = time.perf_counter()
        cloud_prov = self.get_fastest_available_cloud()
        cloud_ready = has_cloud_key if has_cloud_key is not None else (cloud_prov is not None)
        words = len(prompt.split())
        is_heavy_arch = any(k in prompt.lower() for k in ("arquitetura", "multiplos arquivos", "refatore o projeto", "microsservicos", "planeje"))
        if vram_gb < 8.0 and cloud_ready:
            route = "TIER1_MID_PC_PLUS_ULTRA_CLOUD"
            reason = "Mid-range PC: local PII shield + ultra-fast cloud inference"
            self._metrics["cloud_calls"] += 1
        elif not cloud_ready or (words < 220 and not is_heavy_arch):
            route = "TIER2_3_LOCAL_VRAM_INSTANT"
            reason = f"Local GPU ({vram_gb}GB VRAM) Zero-Copy: instant private execution"
            self._metrics["local_fast_calls"] += 1
        else:
            route = "TIER3_PARALLEL_PC_CLOUD_RACE"
            reason = "Parallel PC GPU + Ultra-Fast Cloud race with Zero-Trust PII redaction"
            self._metrics["cloud_calls"] += 1
        decision_ms = round((time.perf_counter() - t0) * 1000.0, 4)
        self._metrics["last_decision_ms"] = decision_ms
        return {
            "route": route,
            "decision_overhead_ms": decision_ms,
            "cloud_provider": cloud_prov["name"] if cloud_prov else "local-only",
            "zero_trust_shield": "ACTIVE",
            "reason": reason,
        }

    def telemetry(self) -> Dict[str, Any]:
        return {
            "accelerator": "Strata Ultra-Low Latency Hybrid Accelerator v3.0",
            "persistent_connections": list(self._pool.keys()),
            "metrics": dict(self._metrics),
        }
