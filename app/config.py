from __future__ import annotations

import json
import os
from pathlib import Path

from PyQt6.QtCore import QSettings

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "index.json"
ICON_FILE = ROOT / "assets" / "icon.png"

APP_DATA = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local")) / "BaikeSpeedrun"
APP_DATA.mkdir(parents=True, exist_ok=True)
WEB_PROFILE_DIR = APP_DATA / "web_profile"
RECORDS_FILE = APP_DATA / "records.json"

SETTINGS = QSettings("BaikeSpeedrun", "BaikeSpeedrun")

DEFAULT_THEME = "auto"


def get_theme() -> str:
    value = str(SETTINGS.value("appearance/theme", DEFAULT_THEME))
    return value if value in ("auto", "light", "dark") else DEFAULT_THEME


def set_theme(value: str) -> None:
    SETTINGS.setValue("appearance/theme", value)


def get_pool_raw() -> list[str] | None:
    raw = SETTINGS.value("pool", "")
    if not raw:
        return None
    try:
        data = json.loads(str(raw))
        if isinstance(data, list):
            return [str(x) for x in data if str(x).strip()]
    except Exception:
        pass
    return None


def set_pool_raw(pool: list[str]) -> None:
    SETTINGS.setValue("pool", json.dumps(pool, ensure_ascii=False))


def reset_pool_raw() -> None:
    SETTINGS.remove("pool")
