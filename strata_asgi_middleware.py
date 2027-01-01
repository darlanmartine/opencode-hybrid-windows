import json
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from strata_gateway_hook import record_gateway_proof_async
from strata_crypto_engine import StrataTrustEngine

class StrataProofMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        if request.url.path == "/v1/strata/proof" and request.method == "GET":
            eng = StrataTrustEngine()
            ok, ledger_msg = StrataTrustEngine.verify_ledger_chain()
            return JSONResponse({
                "protocol": "STRATA-POC-V1",
                "node_id": eng.node_id,
                "ledger_verified": ok,
                "ledger_status": ledger_msg,
                "public_key_pem": eng.pub_pem_str
            })
        raw_body = b""
        if request.url.path.endswith("/chat/completions") and request.method == "POST":
            raw_body = await request.body()
        response = await call_next(request)
        if raw_body and response.status_code == 200:
            record_gateway_proof_async(raw_body.decode("utf-8", errors="ignore")[:2048], f"HTTP_{response.status_code}", "GATEWAY_LIVE_PASS", 0)
            response.headers["X-Strata-Protocol"] = "STRATA-POC-V1"
        return response