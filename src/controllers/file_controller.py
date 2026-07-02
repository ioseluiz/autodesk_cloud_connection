from __future__ import annotations

from PyQt6.QtCore import QObject, QThread, pyqtSignal

from src.config.settings import Settings
from src.models.file_item import FileItem
from src.services.acc_service import ACCError, ACCService


class _FileLoadWorker(QObject):
    finished = pyqtSignal(object, str)  # (list[FileItem] | None, error_message)

    def __init__(self, acc_service: ACCService, project_id: str, folder_id: str) -> None:
        super().__init__()
        self._acc = acc_service
        self._project_id = project_id
        self._folder_id = folder_id

    def run(self) -> None:
        try:
            files = self._acc.list_folder_contents(self._project_id, self._folder_id)
            self.finished.emit(files, "")
        except ACCError as exc:
            self.finished.emit(None, str(exc))
        except Exception as exc:  # noqa: BLE001
            self.finished.emit(None, f"Unexpected error loading files: {exc}")


class FileController(QObject):
    files_loaded = pyqtSignal(list)  # list[FileItem]
    load_failed = pyqtSignal(str)
    loading_changed = pyqtSignal(bool)

    def __init__(
        self,
        acc_service: ACCService,
        settings: Settings,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._acc = acc_service
        self._settings = settings
        self._thread: QThread | None = None
        self._worker: _FileLoadWorker | None = None

    def load_files(self) -> None:
        if self._thread is not None and self._thread.isRunning():
            return  # A load is already in flight.

        self.loading_changed.emit(True)
        self._thread = QThread(self)
        self._worker = _FileLoadWorker(
            self._acc, self._settings.project_id, self._settings.folder_id
        )
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.finished.connect(self._on_finished)
        self._worker.finished.connect(self._thread.quit)
        self._worker.finished.connect(self._worker.deleteLater)
        self._thread.finished.connect(self._thread.deleteLater)
        self._thread.start()

    def _on_finished(self, files: list[FileItem] | None, error: str) -> None:
        self.loading_changed.emit(False)
        self._thread = None
        if files is None:
            self.load_failed.emit(error)
            return
        self.files_loaded.emit(files)
