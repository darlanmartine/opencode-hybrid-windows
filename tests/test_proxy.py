import unittest
from proxy_hibrido import safe_eval_math, symbolic_validate_output, mask_pii_and_compress

class TestHybridEngine(unittest.TestCase):
    def test_safe_eval_math_valid(self):
        res = safe_eval_math("Calcule 18450 * 365 * 0.35")
        self.assertIsNotNone(res)
        self.assertIn("2356987.5", res)

    def test_safe_eval_math_blocks_code_injection(self):
        res = safe_eval_math("__import__('os').system('echo hack')")
        self.assertIsNone(res)

    def test_symbolic_validate_python_ast(self):
        valid = "```python\ndef soma(a, b):\n    return a + b\n```"
        invalid = "```python\ndef quebrado(:\n    pass\n```"
        self.assertEqual(symbolic_validate_output(valid), "VALIDATED_AST_OK")
        self.assertTrue(symbolic_validate_output(invalid).startswith("AST_WARN"))

    def test_pii_masking_and_compression(self):
        msgs = [{"role": "user", "content": "Meu CPF e 123.456.789-00 e email teste@dominio.com\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n\n\nFim"}]
        cleaned, saved = mask_pii_and_compress(msgs)
        content = cleaned[0]["content"]
        self.assertNotIn("123.456.789-00", content)
        self.assertNotIn("teste@dominio.com", content)
        self.assertIn("[REDACTED_LOCAL_PII]", content)
        self.assertGreater(saved, 0)

if __name__ == "__main__":
    unittest.main(verbosity=2)
