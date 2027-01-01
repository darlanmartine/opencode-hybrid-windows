import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents
sys.path.insert(0, str(ROOT))

from src.inference_engine import StrataInferenceEngine

class TestStrataInferenceEngine(unittest.TestCase):
    def setUp(self):
        self.engine = StrataInferenceEngine(models_dir="models", profile="125B_COMPRIMIDO")

    def test_01_hardware_and_125b_profile(self):
        hw = self.engine.detect_hardware()
        self.assertEqual(hw["active_profile"], "125B_COMPRIMIDO")
        self.assertEqual(hw["draft_token_budget"], 120)
        self.assertIn("RX 6750 XT", hw["gpu_target"])

    def test_02_constrained_json_decoding_valid(self):
        msgs = [
            {"role": "system", "content": "Responda apenas em JSON valido."},
            {"role": "user", "content": "Negocio: Clinica Odonto\nNicho/Cidade: Aguas Lindas\nOferta Principal: Avaliacao"},
        ]
        res = self.engine.generate(msgs, json_mode=True)
        parsed = json.loads(res["text"])
        self.assertIsInstance(parsed, dict); self.assertGreater(len(parsed), 0)
        self.assertIn("whatsapp_pitch", parsed)
        self.assertTrue(res["json_constrained"])

    def test_03_prefix_kv_cache_accelerates_repeat_calls(self):
        msgs = [
            {"role": "system", "content": "Sistema Strata v6"},
            {"role": "user", "content": "Gerar resumo tecnico"},
        ]
        first = self.engine.generate(msgs, json_mode=False)
        second = self.engine.generate(msgs, json_mode=False)
        self.assertEqual(second["source"], "prefix_kv_cache")
        self.assertLessEqual(second["ttft_ms"], first["total_ms"] + 5.0)

    def test_04_json_repair_strips_markdown_fences(self):
        dirty = '```json\n{"ok": true, "valor": 42}\n```'
        repaired = StrataInferenceEngine.validate_or_repair_json(dirty)
        self.assertEqual(json.loads(repaired), {"ok": True, "valor": 42})

    def test_05_telemetry_structure(self):
        self.engine.generate([{"role": "user", "content": "ping"}])
        tel = self.engine.telemetry()
        self.assertEqual(tel["engine"], "Strata Native Inference Engine v6.0.0")
        self.assertEqual(tel["active_profile"], "125B_COMPRIMIDO")

if __name__ == "__main__":
    unittest.main()
