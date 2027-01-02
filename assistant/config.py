"""Settings, kept in a small JSON file in the user's own folder."""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

APP_DIR_NAME = "AllInOneAssistantPro"

#: Every setting, with the value used when the file is missing or broken.
DEFAULTS: Dict[str, Any] = {
    "assistant_name": "",
    "assistant_gender": "",
    "user_title": "",
    "assistant_role": "",
    "news_enabled": False,
    "role": "",
    "listen_on_start": True,
    "home_place": "",
    "live_listening": True,
    "wake_line": "full",
    "microphone_enabled": True,
    "ai_fallback_provider": "",
    "ai_fallback_model": "",
    "speech_enabled": True,
    "speech_voice": "",
    "speech_voice_language": "english",
    "speech_rate": 0,
    "speech_volume": 100,
    "ai_provider": "",
    "ai_base_url": "",
    "ai_key": "",
    "ai_model": "",
    "model_weight": "light",
    "ai_timeout": 30,
    "allow_model_commands": True,
    "openclo_port": 0,
    "openclo_token": "",
    "openclaw_hosted_url": "",
    "openclaw_hosted_key": "",
    "openclaw_hosted_model": "openclaw",
    "stt_engine": "auto",
    "stt_language": "auto",
    "stt_model": "small",
    "stt_seconds": 6,
    "stt_second_ear": "auto",
    "stt_words": "",
    "stt_device": "",
    "stt_api_url": "",
    "stt_api_key": "",
    "stt_api_model": "whisper-1",
    "speech_backend": "",
    "kokoro_model": "",
    "kokoro_voices": "",
    "piper_binary": "",
    "piper_model": "",
    "coqui_model": "",
    "f5tts_model": "",
    "qwen_tts_key": "",
    "qwen_tts_model": "qwen-tts",
    "cosyvoice_model": "",
    "melotts_language": "EN",
    "styletts2_model": "",
    "styletts2_sample": "",
    "parler_model": "parler-tts/parler-tts-mini-v1",
    "parler_description": "A clear, calm voice speaking at a normal pace.",
    "chatterbox_model": "",
    "chatterbox_language": "en",
    "chatterbox_t3": "",
    "chatterbox_api_key": "",
    "allow_power_actions": False,
    "allow_file_delete": False,
    "allow_typing": False,
}

INT_RANGES = {"speech_rate": (-10, 10), "speech_volume": (0, 100), "ai_timeout": (5, 300),
              "openclo_port": (0, 65535), "stt_seconds": (1, 30)}


def default_config_dir() -> Path:
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or str(Path.home())
        return Path(base) / APP_DIR_NAME
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / APP_DIR_NAME


def parse_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in {"1", "true", "yes", "on", "y"}:
        return True
    if text in {"0", "false", "no", "off", "n"}:
        return False
    raise ValueError("expected yes or no, got: " + str(value))


class Config:
    """Loaded settings plus the file they came from."""

    def __init__(self, path: Path, data: Dict[str, Any]) -> None:
        self.path = Path(path)
        self._data = data

    @classmethod
    def load(cls, path: Optional[str] = None) -> "Config":
        target = Path(path) if path else default_config_dir() / "config.json"
        data: Dict[str, Any] = dict(DEFAULTS)
        if target.exists():
            try:
                loaded = json.loads(target.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                loaded = None
            if isinstance(loaded, dict):
                for key, value in loaded.items():
                    if key in DEFAULTS:
                        try:
                            data[key] = cls._validate(key, value)
                        except (KeyError, ValueError):
                            continue
        return cls(target, data)

    @staticmethod
    def _validate(key: str, value: Any) -> Any:
        if key not in DEFAULTS:
            raise KeyError("unknown setting: " + key)
        default = DEFAULTS[key]
        if isinstance(default, bool):
            return parse_bool(value)
        if isinstance(default, str):
            return str(value).strip()
        if isinstance(default, int):
            try:
                number = int(str(value).strip())
            except (TypeError, ValueError) as exc:
                raise ValueError(key + " must be a whole number") from exc
            low, high = INT_RANGES[key]
            if not low <= number <= high:
                raise ValueError(key + " must be between " + str(low) + " and " + str(high))
            return number
        return value

    def get(self, key: str, default: Any = None) -> Any:
        if key in self._data:
            return self._data[key]
        if key in DEFAULTS:
            return DEFAULTS[key]
        return default

    def set(self, key: str, value: Any) -> Any:
        self._data[key] = self._validate(key, value)
        return self._data[key]

    def as_dict(self) -> Dict[str, Any]:
        return dict(self._data)

    def keys(self) -> List[str]:
        return list(DEFAULTS)

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        handle, temp_path = tempfile.mkstemp(dir=str(self.path.parent), suffix=".tmp")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                json.dump(self._data, stream, indent=2, sort_keys=True)
                stream.write("\n")
            os.replace(temp_path, self.path)
        except OSError:
            try:
                os.unlink(temp_path)
            except OSError:
                pass
            raise
