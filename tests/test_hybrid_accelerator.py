import time
import unittest
from src.hybrid_accelerator import HybridNetworkAccelerator

class TestHybridAccelerator(unittest.TestCase):
    def test_01_zero_trust_redacts_secrets_before_network(self):
        acc = HybridNetworkAccelerator()
        msgs = [{"role": "user", "content": "CPF 123.456.789-00 e key sk-proj1234567890abcdef12345"}]
        clean, count = acc.sanitize_for_cloud(msgs)
        self.assertGreaterEqual(count, 2)
        self.assertNotIn("123.456.789-00", clean[0]["content"])

    def test_02_fast_context_compression_reduces_network_payload(self):
        acc = HybridNetworkAccelerator()
        nl = chr(10)
        raw_text = "linha 1   " + (nl * 4) + "linha 2   "
        msgs = [{"role": "user", "content": raw_text}]
        comp = acc.fast_context_compress(msgs)
        self.assertEqual(comp[0]["content"], "linha 1" + (nl * 2) + "linha 2")
        self.assertGreater(acc.telemetry()["metrics"]["bytes_saved_compression"], 0)

    def test_03_parallel_race_picks_fastest_engine(self):
        acc = HybridNetworkAccelerator()
        def slow_cloud():
            time.sleep(0.15)
            return {"text": "cloud"}
        def fast_local():
            return {"text": "local_instant"}
        res = acc.race_local_and_cloud(local_fn=fast_local, cloud_fn=slow_cloud)
        self.assertEqual(res["text"], "local_instant")
        self.assertEqual(res["race_winner"], "LOCAL_GPU_ZERO_COPY")

    def test_04_tier_routing_decisions(self):
        acc = HybridNetworkAccelerator()
        p1 = acc.decide_execution_plan("Crie uma API REST", vram_gb=4.0, has_cloud_key=True)
        self.assertEqual(p1["route"], "TIER1_MID_PC_PLUS_ULTRA_CLOUD")
        p2 = acc.decide_execution_plan("Crie uma funcao Python", vram_gb=12.0, has_cloud_key=True)
        self.assertEqual(p2["route"], "TIER2_3_LOCAL_VRAM_INSTANT")
        p3 = acc.decide_execution_plan("Planeje a arquitetura de microsservicos completa", vram_gb=24.0, has_cloud_key=True)
        self.assertEqual(p3["route"], "TIER3_PARALLEL_PC_CLOUD_RACE")

if __name__ == "__main__":
    unittest.main()
