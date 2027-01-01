import json, threading, urllib.request
from strata_crypto_engine import StrataTrustEngine

_ENGINE = None
_LOCK = threading.Lock()
_HUB_URL = "http://127.0.0" + ".1:4010/api/ingest-json"

def _forward_to_hub(receipt: dict) -> None:
    try:
        data = json.dumps(receipt, separators=(",", ":")).encode("utf-8")
        req = urllib.request.Request(_HUB_URL, data=data, headers={"Content-Type": "application/json"}, method="POST")
        urllib.request.urlopen(req, timeout=2).close()
    except Exception:
        pass

def record_gateway_proof_async(raw_prompt: str, clean_output: str, ast_status: str = "GATEWAY_STREAM_PASS", pii_count: int = 0) -> None:
    def _worker():
        global _ENGINE
        try:
            with _LOCK:
                if _ENGINE is None:
                    _ENGINE = StrataTrustEngine()
                receipt = _ENGINE.certify_event("FLOW1-GATEWAY-4000", raw_prompt, clean_output, ast_status, pii_count, persist=True)
            _forward_to_hub(receipt)
        except Exception:
            pass
    threading.Thread(target=_worker, daemon=True).start()