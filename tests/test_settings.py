import tempfile
import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from settings import Settings
class SettingsTests(unittest.TestCase):
    def test_round_trip_and_permissions(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.ini"; settings = Settings(path); settings.gateway = "vpn.example.com"; settings.autostart = True; settings.save(); loaded = Settings(path)
            self.assertEqual(loaded.gateway, "vpn.example.com"); self.assertTrue(loaded.autostart); self.assertEqual(path.stat().st_mode & 0o777, 0o600)
if __name__ == "__main__": unittest.main()

