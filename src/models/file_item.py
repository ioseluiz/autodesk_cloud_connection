from __future__ import annotations

from dataclasses import dataclass


@dataclass
class FileItem:
    item_id: str
    name: str
    file_type: str
    size: int | None
    last_modified: str
    modified_by: str
    version: int | None

    @property
    def size_display(self) -> str:
        if self.size is None:
            return ""
        value = float(self.size)
        for unit in ("B", "KB", "MB", "GB", "TB"):
            if value < 1024 or unit == "TB":
                return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} {unit}"
            value /= 1024
        return f"{value:.1f} TB"
