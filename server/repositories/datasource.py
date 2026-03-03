from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, BinaryIO, Optional
import io
import urllib.request

class DataSource(Protocol):
    def open(self, relative_path: str) -> BinaryIO:
        ...

@dataclass(frozen=True)
class LocalFileSource:
    base_dir: Path

    def open(self, relative_path: str) -> BinaryIO:
        path = (self.base_dir / relative_path).resolve()
        return open(path, "rb")
