import unittest
from src.auto_bootstrap import select_recommended_model

class TestAutoBootstrap(unittest.TestCase):
    def test_01_high_vram_selects_7b_model(self):
        m = select_recommended_model(12.0)
        self.assertIn("7b", m["filename"].lower())

    def test_02_mid_spec_pc_selects_compact_1_5b_model(self):
        m = select_recommended_model(4.0)
        self.assertIn("1.5b", m["filename"].lower())

if __name__ == "__main__":
    unittest.main()
