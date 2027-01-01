import hashlib
import hmac
import json
from datetime import datetime, timezone
from typing import Any, Dict

class SignedAuditLedger:
    def __init__(self, secret_key: str = "strata-zero-trust-secret") -> None:
        self._key = secret_key.encode("utf-8")

    def _sign_payload(self, payload: Dict[str, Any]) -> str:
        canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
        return hmac.new(self._key, canonical, hashlib.sha256).hexdigest()

    def record_event(self, route: str, redacted_count: int, latency_ms: float) -> Dict[str, Any]:
        base = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "route": route,
            "redacted_count": int(redacted_count),
            "latency_ms": round(float(latency_ms), 4),
        }
        return {**base, "signature": self._sign_payload(base)}

    def verify_event(self, event: Dict[str, Any]) -> bool:
        sig = event.get("signature", "")
        if not sig or not isinstance(sig, str):
            return False
        base = {k: v for k, v in event.items() if k != "signature"}
        expected = self._sign_payload(base)
        return hmac.compare_digest(sig, expected)
