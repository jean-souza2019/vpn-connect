import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from vpn import sanitize_log
class VPNTests(unittest.TestCase):
    def test_sanitizes_sensitive_values(self):
        result = sanitize_log("cookie=abc123 password=secret SAMLResponse=xyz"); self.assertNotIn("abc123", result); self.assertNotIn("secret", result); self.assertNotIn("xyz", result); self.assertIn("[redacted]", result)
    def test_keeps_diagnostic_text(self): self.assertIn("Connected", sanitize_log("Connected to gateway"))
if __name__ == "__main__": unittest.main()

