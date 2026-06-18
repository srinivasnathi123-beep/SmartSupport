import json
import os
from pathlib import Path
from typing import Any

from config import SESSION_DIR


class LocalFileCheckpointer:
    def __init__(self, session_dir: str = SESSION_DIR):
        self.session_dir = session_dir
        os.makedirs(session_dir, exist_ok=True)

    def _path(self, thread_id: str) -> Path:
        return Path(self.session_dir) / f"{thread_id}.json"

    def put(self, config: dict, checkpoint: dict, metadata: dict | None = None) -> None:
        thread_id = config["configurable"]["thread_id"]
        path = self._path(thread_id)
        tmp = path.with_suffix(".tmp")
        payload = {"checkpoint": checkpoint, "metadata": metadata or {}}
        tmp.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
        tmp.replace(path)

    def get(self, config: dict) -> dict[str, Any] | None:
        path = self._path(config["configurable"]["thread_id"])
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def list(self, config: dict | None = None) -> list[dict]:
        sessions = []
        for path in Path(self.session_dir).glob("*.json"):
            sessions.append(json.loads(path.read_text(encoding="utf-8")))
        return sessions
