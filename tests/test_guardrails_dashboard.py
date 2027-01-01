import unittest
from src.neuro_guardrails import check_shell_safety, validate_structured_blocks, classify_route_complexity
from src.dashboard_ui import DASHBOARD_HTML

class TestGuardrailsAndDashboard(unittest.TestCase):
    def test_01_blocks_destructive_commands(self):
        ok, msg = check_shell_safety("Execute rm -rf / no servidor")
        self.assertFalse(ok)
        self.assertIn("BLOCKED_DANGEROUS_CMD", msg)

    def test_02_allows_safe_commands(self):
        ok, msg = check_shell_safety("Liste os arquivos da pasta src com ls -la")
        self.assertTrue(ok)
        self.assertEqual(msg, "SAFE")

    def test_03_validates_json_blocks_and_complexity(self):
        valid_md = "Aqui esta:\n```json\n{\"ok\": true}\n```"
        self.assertEqual(validate_structured_blocks(valid_md), "VALIDATED_ALL_OK")
        self.assertEqual(classify_route_complexity("Extraia o json deste texto"), "NATIVE_FAST")
        self.assertIn("/v1/engine/telemetry", DASHBOARD_HTML)

if __name__ == "__main__":
    unittest.main()
