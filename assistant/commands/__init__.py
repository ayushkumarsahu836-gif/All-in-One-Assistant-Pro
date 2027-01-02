"""Command modules.

Each module registers its commands when it is imported. ``load_all`` imports
every module once, so the registry is complete before the prompt appears.
"""
from __future__ import annotations

import importlib
from typing import List

MODULES = (
    "core",
    "apps",
    "appnote_cmd",
    "web",
    "system",
    "timers_cmd",
    "notes_cmd",
    "files_cmd",
    "text_cmd",
    "everyday_cmd",
    "words_cmd",
    "menu_cmd",
    "doctor_cmd",
    "offline_cmd",
    "ai_cmd",
    "todo_cmd",
    "tools_cmd",
    "report_cmd",
    "skills_cmd",
    "install_cmd",
    "openclo_cmd",
    "voiceaccess_cmd",
)

_loaded: List[str] = []


def load_all(force: bool = False) -> None:
    for name in MODULES:
        full = __name__ + "." + name
        if not force and full in _loaded:
            continue
        importlib.import_module(full)
        if full not in _loaded:
            _loaded.append(full)
