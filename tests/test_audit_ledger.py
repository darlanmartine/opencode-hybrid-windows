import unittest
from src.audit_ledger import SignedAuditLedger

class TestSignedAuditLedger(unittest.TestCase):
    def test_01_records_and_verifies_authentic_event(self):
        ledger = SignedAuditLedger(secret_key="test-key-2027")
        ev = ledger.record_event(route="TIER2_3_LOCAL_VRAM_INSTANT", redacted_count=2, latency_ms=2.709)
        self.assertTrue(ledger.verify_event(ev))

    def test_02_detects_tampering_on_any_field(self):
        ledger = SignedAuditLedger(secret_key="test-key-2027")
        ev = ledger.record_event(route="TIER2_3_LOCAL_VRAM_INSTANT", redacted_count=2, latency_ms=2.709)
        tampered = {**ev, "redacted_count": 0}
        self.assertFalse(ledger.verify_event(tampered))

if __name__ == "__main__":
    unittest.main()
