"""Persistent, non-secret application settings."""
from __future__ import annotations
import configparser
import os
from pathlib import Path

APP_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "vpn-connect"
SETTINGS_FILE = APP_DIR / "settings.ini"

class Settings:
    def __init__(self, path: Path = SETTINGS_FILE):
        self.path = Path(path); self.gateway = ""; self.autostart = False; self.load()
    def load(self) -> None:
        parser = configparser.ConfigParser()
        if self.path.is_file(): parser.read(self.path, encoding="utf-8")
        self.gateway = parser.get("vpn", "gateway", fallback="").strip()
        self.autostart = parser.getboolean("application", "autostart", fallback=False)
    def save(self) -> None:
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        parser = configparser.ConfigParser()
        parser["vpn"] = {"gateway": self.gateway}
        parser["application"] = {"autostart": str(self.autostart).lower()}
        with self.path.open("w", encoding="utf-8") as stream: parser.write(stream)
        self.path.chmod(0o600)

