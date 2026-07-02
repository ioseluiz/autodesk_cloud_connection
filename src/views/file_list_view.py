from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QStandardItem, QStandardItemModel
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from src.models.file_item import FileItem


COLUMNS = ["Name", "Type", "Size", "Last Modified", "Version"]


class FileListView(QWidget):
    refresh_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        self._model = QStandardItemModel(0, len(COLUMNS), self)
        self._model.setHorizontalHeaderLabels(COLUMNS)

        self._table = QTableView(self)
        self._table.setModel(self._model)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setAlternatingRowColors(True)
        self._table.verticalHeader().setVisible(False)
        header = self._table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for i in range(1, len(COLUMNS)):
            header.setSectionResizeMode(i, QHeaderView.ResizeMode.ResizeToContents)

        self._status = QLabel("")
        self._status.setStyleSheet("color: #555;")

        self._refresh_button = QPushButton("Refresh")
        self._refresh_button.clicked.connect(self.refresh_requested.emit)

        top = QHBoxLayout()
        top.addWidget(self._status, 1)
        top.addWidget(self._refresh_button, 0)

        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self._table)
        layout.setContentsMargins(12, 12, 12, 12)

    def set_files(self, files: list[FileItem]) -> None:
        self._model.removeRows(0, self._model.rowCount())
        for file in files:
            name_item = QStandardItem(file.name)
            type_item = QStandardItem(file.file_type)
            size_item = QStandardItem(file.size_display)
            modified_display = file.last_modified
            modified_item = QStandardItem(modified_display)
            if file.modified_by:
                modified_item.setToolTip(f"Modified by {file.modified_by}")
            version_item = QStandardItem("" if file.version is None else str(file.version))

            for item in (size_item, version_item):
                item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

            self._model.appendRow([name_item, type_item, size_item, modified_item, version_item])
        self._status.setText(f"{len(files)} item(s)")

    def set_status(self, message: str, is_error: bool = False) -> None:
        color = "#b00020" if is_error else "#555"
        self._status.setStyleSheet(f"color: {color};")
        self._status.setText(message)

    def set_busy(self, busy: bool) -> None:
        self._refresh_button.setDisabled(busy)
        if busy:
            self._status.setText("Loading...")
            self._status.setStyleSheet("color: #555;")
