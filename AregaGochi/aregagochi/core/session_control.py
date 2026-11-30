"""Cooperative stop request shared by this user's running game instances."""

from pathlib import Path
from uuid import uuid4

from aregagochi import config


class StopRequest:
    def __init__(self, folder: Path | None = None):
        self.path = (folder if folder is not None else config.get_save_dir()) / config.STOP_REQUEST_NAME
        self.initial = self.read()

    def read(self) -> str:
        try:
            with self.path.open(encoding="ascii") as stream:
                return stream.read(64)
        except (OSError, UnicodeError):
            return ""

    def requested(self) -> bool:
        current = self.read()
        return bool(current) and current != self.initial

    def send(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(uuid4().hex, encoding="ascii")
