import unittest
from src.hardware_scaler import EnterpriseHardwareScaler

class TestEnterpriseHardwareScaler(unittest.TestCase):
    def test_01_full_vram_for_12gb_workstation_with_7b_model(self):
        cfg = EnterpriseHardwareScaler.compute_optimal_runtime(model_size_gb=4.7, override_vram_gb=12.0)
        self.assertEqual(cfg["tier"], "FULL_VRAM_ZERO_COPY")
        self.assertEqual(cfg["n_gpu_layers"], -1)

    def test_02_enterprise_server_24gb_vram_scales_context_to_16k(self):
        cfg = EnterpriseHardwareScaler.compute_optimal_runtime(model_size_gb=18.0, override_vram_gb=24.0)
        self.assertEqual(cfg["tier"], "FULL_VRAM_ZERO_COPY")
        self.assertEqual(cfg["n_ctx"], 16384)

    def test_03_massive_model_auto_splits_safely_without_oom(self):
        cfg = EnterpriseHardwareScaler.compute_optimal_runtime(model_size_gb=54.0, override_vram_gb=24.0)
        self.assertEqual(cfg["tier"], "HYBRID_VRAM_RAM_SPLIT")
        self.assertGreater(cfg["n_gpu_layers"], 0)

if __name__ == "__main__":
    unittest.main()
