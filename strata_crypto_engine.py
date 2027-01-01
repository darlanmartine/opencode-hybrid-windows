import os, sys, json, time, base64, hashlib, platform

try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives import serialization
except ImportError:
    raise SystemExit("Install cryptography: pip install cryptography")

KEY_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".strata_vault")
PRIV_BLOB = os.path.join(KEY_DIR, "node_ed25519.dpapi")
PUB_PEM = os.path.join(KEY_DIR, "node_ed25519.pub.pem")
CHAIN_LOG = os.path.join(KEY_DIR, "merkle_ledger.jsonl")

def _dpapi_protect(raw: bytes) -> bytes:
    import ctypes
    from ctypes import wintypes
    class DATA_BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_byte))]
    buf = ctypes.create_string_buffer(raw, len(raw))
    in_b = DATA_BLOB(len(raw), ctypes.cast(buf, ctypes.POINTER(ctypes.c_byte)))
    out_b = DATA_BLOB()
    if not ctypes.windll.crypt32.CryptProtectData(ctypes.byref(in_b), "StrataEd25519", None, None, None, 0, ctypes.byref(out_b)):
        raise RuntimeError("Windows DPAPI CryptProtectData failed")
    res = ctypes.string_at(out_b.pbData, out_b.cbData)
    ctypes.windll.kernel32.LocalFree(out_b.pbData)
    return res

def _dpapi_unprotect(enc: bytes) -> bytes:
    import ctypes
    from ctypes import wintypes
    class DATA_BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_byte))]
    buf = ctypes.create_string_buffer(enc, len(enc))
    in_b = DATA_BLOB(len(enc), ctypes.cast(buf, ctypes.POINTER(ctypes.c_byte)))
    out_b = DATA_BLOB()
    if not ctypes.windll.crypt32.CryptUnprotectData(ctypes.byref(in_b), None, None, None, None, 0, ctypes.byref(out_b)):
        raise RuntimeError("Windows DPAPI CryptUnprotectData failed (wrong machine/user or tampered blob)")
    res = ctypes.string_at(out_b.pbData, out_b.cbData)
    ctypes.windll.kernel32.LocalFree(out_b.pbData)
    return res

class StrataTrustEngine:
    def __init__(self, ephemeral: bool = False):
        self.ephemeral = ephemeral or (platform.system() != "Windows")
        if self.ephemeral:
            self.sk = Ed25519PrivateKey.generate()
        else:
            os.makedirs(KEY_DIR, exist_ok=True)
            if not os.path.exists(PRIV_BLOB):
                sk = Ed25519PrivateKey.generate()
                raw_sk = sk.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption())
                with open(PRIV_BLOB, "wb") as f:
                    f.write(_dpapi_protect(raw_sk))
                with open(PUB_PEM, "wb") as f:
                    f.write(sk.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
            raw_sk = _dpapi_unprotect(open(PRIV_BLOB, "rb").read())
            self.sk = Ed25519PrivateKey.from_private_bytes(raw_sk)
        self.pk = self.sk.public_key()
        self.pub_pem_str = self.pk.public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode("utf-8").strip()
        self.node_id = self.derive_node_id(self.pk)

    @staticmethod
    def derive_node_id(pk) -> str:
        raw_pk = pk.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        return hashlib.sha256(raw_pk).hexdigest()[:24]

    def _last_state(self) -> tuple[int, str]:
        if self.ephemeral or not os.path.exists(CHAIN_LOG):
            return 0, "0" * 64
        with open(CHAIN_LOG, "r", encoding="utf-8") as f:
            lines = [l.strip() for l in f if l.strip()]
        if not lines:
            return 0, "0" * 64
        last = json.loads(lines[-1])["receipt"]
        return last["block_index"] + 1, last["block_hash"]

    def certify_event(self, flow: str, raw_input: str, sanitized_output: str, ast_status: str, pii_blocked: int, persist: bool = True) -> dict:
        salt = os.urandom(32)
        zk_commitment = hashlib.sha256(salt + raw_input.encode("utf-8")).hexdigest()
        del salt
        out_digest = hashlib.sha256(sanitized_output.encode("utf-8")).hexdigest()
        idx, prev_hash = self._last_state()

        payload = {
            "protocol": "STRATA-POC-V1",
            "block_index": idx,
            "node_id": self.node_id,
            "key_custody": "EPHEMERAL_CI_RAM" if self.ephemeral else "WINDOWS_DPAPI_HARDWARE",
            "timestamp_utc": round(time.time(), 6),
            "flow": flow,
            "prev_block_hash": prev_hash,
            "zk_input_commitment": zk_commitment,
            "output_sha256": out_digest,
            "ast_gate": ast_status,
            "pii_entities_scrubbed": int(pii_blocked)
        }
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        payload["block_hash"] = hashlib.sha256(canonical).hexdigest()

        signed_bytes = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        sig_b64 = base64.b64encode(self.sk.sign(signed_bytes)).decode("ascii")
        receipt = {
            "receipt": payload,
            "ed25519_signature_b64": sig_b64,
            "public_key_pem": self.pub_pem_str
        }
        if persist and not self.ephemeral:
            with open(CHAIN_LOG, "a", encoding="utf-8") as f:
                f.write(json.dumps(receipt, separators=(",", ":")) + "\n")
        return receipt

    @classmethod
    def verify_receipt(cls, receipt_obj: dict) -> tuple[bool, str]:
        try:
            payload = receipt_obj["receipt"]
            sig = base64.b64decode(receipt_obj["ed25519_signature_b64"])
            pk = serialization.load_pem_public_key(receipt_obj["public_key_pem"].encode("utf-8"))
            if cls.derive_node_id(pk) != payload["node_id"]:
                return False, "REJECTED: public_key_pem does not match claimed node_id"
            check_copy = dict(payload)
            claimed_hash = check_copy.pop("block_hash")
            canonical = json.dumps(check_copy, sort_keys=True, separators=(",", ":")).encode("utf-8")
            if hashlib.sha256(canonical).hexdigest() != claimed_hash:
                return False, "TAMPERED: Merkle block_hash mismatch"
            signed_bytes = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
            pk.verify(sig, signed_bytes)
            return True, f"VERIFIED [Block #{payload['block_index']} | Node {payload['node_id'][:12]} | Hash {claimed_hash[:16]}]"
        except Exception as e:
            return False, f"INVALID SIGNATURE: {e}"

    @classmethod
    def verify_ledger_chain(cls, ledger_path: str = CHAIN_LOG) -> tuple[bool, str]:
        if not os.path.exists(ledger_path):
            return False, "Ledger not found"
        with open(ledger_path, "r", encoding="utf-8") as f:
            entries = [json.loads(l) for l in f if l.strip()]
        expected_prev = "0" * 64
        for i, entry in enumerate(entries):
            ok, msg = cls.verify_receipt(entry)
            if not ok:
                return False, f"Chain broken at block {i}: {msg}"
            r = entry["receipt"]
            if r["block_index"] != i or r["prev_block_hash"] != expected_prev:
                return False, f"Chain continuity broken at block {i} (deleted or reordered block)"
            expected_prev = r["block_hash"]
        return True, f"FULL MERKLE LEDGER VERIFIED: {len(entries)} blocks intact"

if __name__ == "__main__":
    eng = StrataTrustEngine()
    r = eng.certify_event("FLOW1-GATEWAY-4000", "Secret CPF 000.111.222-33", "Secret CPF [REDACTED]", "AST_PASS", 1)
    print("1. Receipt Check :", StrataTrustEngine.verify_receipt(r))

    t1 = json.loads(json.dumps(r))
    t1["receipt"]["ast_gate"] = "AST_BYPASSED"
    print("2. Tamper Data   :", StrataTrustEngine.verify_receipt(t1))

    rogue_sk = Ed25519PrivateKey.generate()
    t2 = json.loads(json.dumps(r))
    t2["public_key_pem"] = rogue_sk.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode("utf-8").strip()
    print("3. Rogue Key     :", StrataTrustEngine.verify_receipt(t2))

    print("4. Ledger Audit  :", StrataTrustEngine.verify_ledger_chain())
