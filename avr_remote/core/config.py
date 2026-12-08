"""Small JSON settings file in %APPDATA%\\AVRNetworkRemote."""
from __future__ import annotations

import json
import os
from pathlib import Path


def config_dir() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home())
    p = Path(base) / "AVRNetworkRemote"
    p.mkdir(parents=True, exist_ok=True)
    return p


def load() -> dict:
    f = config_dir() / "config.json"
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save(data: dict) -> None:
    f = config_dir() / "config.json"
    f.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def speaker_backup_file() -> Path:
    return config_dir() / "speaker_setup.json"
