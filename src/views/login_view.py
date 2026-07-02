from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget


class LoginView(QWidget):
    login_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        self._title = QLabel("Autodesk Construction Cloud")
        self._title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._title.setStyleSheet("font-size: 20px; font-weight: 600;")

        self._subtitle = QLabel("Sign in to list files from your configured Docs folder.")
        self._subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._subtitle.setStyleSheet("color: #555;")

        self._login_button = QPushButton("Sign in with Autodesk")
        self._login_button.setMinimumHeight(40)
        self._login_button.clicked.connect(self.login_requested.emit)

        self._status = QLabel("")
        self._status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._status.setStyleSheet("color: #b00020;")
        self._status.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.addStretch(1)
        layout.addWidget(self._title)
        layout.addWidget(self._subtitle)
        layout.addSpacing(16)
        layout.addWidget(self._login_button)
        layout.addWidget(self._status)
        layout.addStretch(2)
        layout.setContentsMargins(60, 40, 60, 40)

    def set_status(self, message: str, is_error: bool = False) -> None:
        self._status.setText(message)
        color = "#b00020" if is_error else "#555"
        self._status.setStyleSheet(f"color: {color};")

    def set_busy(self, busy: bool) -> None:
        self._login_button.setDisabled(busy)
        self._login_button.setText("Waiting for browser..." if busy else "Sign in with Autodesk")
