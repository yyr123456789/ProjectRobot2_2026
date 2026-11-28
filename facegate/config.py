"""Project configuration (JSON, no third-party parser needed)."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, asdict
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = PROJECT_ROOT / "config" / "settings.json"


@dataclass
class Settings:
    camera_index: int = 0
    camera_mode: str = "auto"          # auto | live | sim
    detector: str = "auto"             # auto | haar | centre
    recogniser: str = "auto"           # auto | lbph | template
    threshold: float = 0.70
    cooldown_seconds: float = 2.5
    hold_seconds: float = 1.2
    drive_burst_seconds: float = 0.7
    vault_path: str = "data/vault.json"
    passphrase: str = "change-me-in-production"
    serial_port: str = ""
    transport: str = "auto"            # auto | mock | serial | repl
    log_csv: str = "data/session_log.csv"

    def path(self, value: str) -> Path:
        candidate = Path(value)
        return candidate if candidate.is_absolute() else PROJECT_ROOT / candidate

    @classmethod
    def load(cls, path: str | Path | None = None) -> "Settings":
        target = Path(path) if path else DEFAULT_CONFIG
        settings = cls()
        if target.exists():
            payload = json.loads(target.read_text(encoding="utf-8"))
            for key, value in payload.items():
                if hasattr(settings, key):
                    setattr(settings, key, value)
        # environment overrides keep secrets out of the repository
        settings.passphrase = os.environ.get("FACEGATE_PASSPHRASE", settings.passphrase)
        settings.serial_port = os.environ.get("FACEGATE_PORT", settings.serial_port)
        return settings

    def save(self, path: str | Path | None = None) -> None:
        target = Path(path) if path else DEFAULT_CONFIG
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
