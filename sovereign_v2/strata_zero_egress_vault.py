import os, sys, time, socket, hashlib
STRATA_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if STRATA_ROOT not in sys.path:
    sys.path.insert(0, STRATA_ROOT)

from strata_crypto_engine import StrataTrustEngine
from strata_certify import scrub_pii_and_secrets

class SovereignAirGapVault:
    def __init__(self):
        self.engine = StrataTrustEngine()

    def process_confidential_doc(self, doc_title: str, doc_text: str) -> dict:
        orig_connect = socket.socket.connect
        egress_attempts = []

        def guarded_connect(sock_self, address):
            host = address[0] if isinstance(address, tuple) else str(address)
            if host not in {"127.0.0.1", "localhost", "::1"}:
                egress_attempts.append(host)
                raise ConnectionRefusedError(f"Strata Sovereign Air-Gap Blocked External Socket: {host}")
            return orig_connect(sock_self, address)

        socket.socket.connect = guarded_connect
        try:
            clean_text, pii_count = scrub_pii_and_secrets(doc_text)
            doc_sha256 = hashlib.sha256(doc_text.encode("utf-8")).hexdigest()
        finally:
            socket.socket.connect = orig_connect

        egress_status = "ZERO_EGRESS_VERIFIED_0_BYTES" if not egress_attempts else f"EGRESS_BLOCKED_{len(egress_attempts)}"
        receipt = self.engine.certify_event(
            flow="SOVEREIGN-AIRGAP-VAULT",
            raw_input=f"doc={doc_title}|sha256={doc_sha256}",
            sanitized_output=clean_text,
            ast_status=egress_status,
            pii_blocked=pii_count
        )
        return {"doc_sha256": doc_sha256, "egress_status": egress_status, "pii_scrubbed": pii_count, "receipt": receipt}

if __name__ == "__main__":
    vault = SovereignAirGapVault()
    res = vault.process_confidential_doc("Processo_Sigiloso_001.pdf", "Autor: Joao Silva CPF 111.222.333-44 | Empresa CNPJ 12.345.678/0001-99")  # strata:ignore
    print(f"[AIR-GAP VAULT] {res['egress_status']} | PII Scrubbed={res['pii_scrubbed']} | Verified={StrataTrustEngine.verify_receipt(res['receipt'])[1]}")
