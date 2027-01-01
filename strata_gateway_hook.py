import threading
from strata_crypto_engine import StrataTrustEngine

_ENGINE = None
_LOCK = threading.Lock()

def record_gateway_proof_async(raw_prompt: str, clean_output: str, ast_status: str = "GATEWAY_STREAM_PASS", pii_count: int = 0) -> None:
    def _worker():
        global _ENGINE
        try:
            with _LOCK:
                if _ENGINE is None:
                    _ENGINE = StrataTrustEngine()
                _ENGINE.certify_event("FLOW1-GATEWAY-4000", raw_prompt, clean_output, ast_status, pii_count, persist=True)
        except Exception:
            pass
    threading.Thread(target=_worker, daemon=True).start()
