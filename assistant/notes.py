"""Notes, kept in one small JSON file the user owns."""
from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


class NoteStore:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    def load(self) -> List[Dict[str, Any]]:
        if not self.path.exists():
            return []
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
        if not isinstance(data, list):
            return []
        notes = []
        for item in data:
            if isinstance(item, dict) and isinstance(item.get("text"), str):
                notes.append({"text": item["text"], "created": str(item.get("created", ""))})
        return notes

    def _save(self, notes: List[Dict[str, Any]]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        handle, temp_path = tempfile.mkstemp(dir=str(self.path.parent), suffix=".tmp")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                json.dump(notes, stream, indent=2)
                stream.write("\n")
            os.replace(temp_path, self.path)
        except OSError:
            try:
                os.unlink(temp_path)
            except OSError:
                pass
            raise

    def add(self, text: str) -> Dict[str, Any]:
        text = (text or "").strip()
        if not text:
            raise ValueError("a note needs some text")
        notes = self.load()
        note = {"text": text, "created": datetime.now().strftime("%Y-%m-%d %H:%M")}
        notes.append(note)
        self._save(notes)
        return note

    def all(self) -> List[Dict[str, Any]]:
        return self.load()

    def get(self, number: int) -> Optional[Dict[str, Any]]:
        notes = self.load()
        if 1 <= number <= len(notes):
            return notes[number - 1]
        return None

    def delete(self, number: int) -> Optional[Dict[str, Any]]:
        notes = self.load()
        if not 1 <= number <= len(notes):
            return None
        removed = notes.pop(number - 1)
        self._save(notes)
        return removed

    def clear(self) -> int:
        notes = self.load()
        self._save([])
        return len(notes)
