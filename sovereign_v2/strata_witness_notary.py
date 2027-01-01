import os, sys, hmac, time, json, hashlib
STRATA_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if STRATA_ROOT not in sys.path:
    sys.path.insert(0, STRATA_ROOT)

from strata_crypto_engine import StrataTrustEngine

class StrataWitnessNotary:
    def __init__(self):
        self.engine = StrataTrustEngine()
        self._session_secret = os.urandom(32)

    def issue_action_passport(self, agent_id: str, action_name: str, params: dict, ttl_sec: int = 15) -> dict:
        exp = round(time.time() + ttl_sec, 3)
        body = json.dumps({"agent": agent_id, "action": action_name, "params": params, "exp": exp}, sort_keys=True, separators=(",", ":")).encode("utf-8")
        witness_mac = hmac.new(self._session_secret, body, hashlib.sha256).hexdigest()
        receipt = self.engine.certify_event("WITNESS-PASSPORT-ISSUED", body.decode("utf-8"), f"{action_name}:{witness_mac[:16]}", "WITNESS_SIGNED", 0)
        return {"agent": agent_id, "action": action_name, "params": params, "exp": exp, "witness_mac": witness_mac, "receipt": receipt}

    def authorize_execution(self, passport: dict) -> tuple[bool, str]:
        if time.time() > passport.get("exp", 0):
            return False, "REJECTED: Witness Action Passport Expired"
        body = json.dumps({"agent": passport["agent"], "action": passport["action"], "params": passport["params"], "exp": passport["exp"]}, sort_keys=True, separators=(",", ":")).encode("utf-8")
        expected_mac = hmac.new(self._session_secret, body, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected_mac, passport.get("witness_mac", "")):
            return False, "REJECTED: Forged or Prompt-Injected Action Parameters"
        ok, msg = StrataTrustEngine.verify_receipt(passport["receipt"])
        return ok, f"AUTHORIZED EXECUTION -> {msg}"

if __name__ == "__main__":
    notary = StrataWitnessNotary()
    p = notary.issue_action_passport("opencode-worker", "deploy_prod", {"target": "cluster-br"})
    print("[WITNESS NOTARY] Valid Passport  :", notary.authorize_execution(p))
    forged = json.loads(json.dumps(p))
    forged["params"]["target"] = "attacker-server"
    print("[WITNESS NOTARY] Injected Action :", notary.authorize_execution(forged))