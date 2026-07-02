from __future__ import annotations

from PyQt6.QtWidgets import QMainWindow, QStackedWidget

from src.controllers.auth_controller import AuthController
from src.controllers.file_controller import FileController
from src.models.file_item import FileItem
from src.models.token import Token
from src.views.file_list_view import FileListView
from src.views.login_view import LoginView


class MainWindow(QMainWindow):
    def __init__(
        self,
        auth_controller: AuthController,
        file_controller: FileController,
    ) -> None:
        super().__init__()
        self._auth = auth_controller
        self._files = file_controller

        self.setWindowTitle("ACC Docs File Lister")
        self.resize(960, 600)

        self._stack = QStackedWidget(self)
        self._login_view = LoginView(self)
        self._file_list_view = FileListView(self)
        self._stack.addWidget(self._login_view)
        self._stack.addWidget(self._file_list_view)
        self.setCentralWidget(self._stack)

        self._login_view.login_requested.connect(self._on_login_requested)
        self._file_list_view.refresh_requested.connect(self._files.load_files)

        self._auth.authenticated.connect(self._on_authenticated)
        self._auth.auth_failed.connect(self._on_auth_failed)

        self._files.files_loaded.connect(self._on_files_loaded)
        self._files.load_failed.connect(self._on_files_failed)
        self._files.loading_changed.connect(self._file_list_view.set_busy)

    def _on_login_requested(self) -> None:
        self._login_view.set_busy(True)
        self._login_view.set_status("Complete the sign-in flow in your browser...")
        self._auth.start_login()

    def _on_authenticated(self, _token: Token) -> None:
        self._login_view.set_busy(False)
        self._login_view.set_status("")
        self._stack.setCurrentWidget(self._file_list_view)
        self._files.load_files()

    def _on_auth_failed(self, message: str) -> None:
        self._login_view.set_busy(False)
        self._login_view.set_status(f"Sign-in failed: {message}", is_error=True)

    def _on_files_loaded(self, files: list[FileItem]) -> None:
        self._file_list_view.set_files(files)

    def _on_files_failed(self, message: str) -> None:
        self._file_list_view.set_status(message, is_error=True)
