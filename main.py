from __future__ import annotations

import sys

from PyQt6.QtWidgets import QApplication, QMessageBox

from src.config.settings import ConfigError, Settings
from src.controllers.auth_controller import AuthController
from src.controllers.file_controller import FileController
from src.services.acc_service import ACCService
from src.services.oauth_service import OAuthService
from src.views.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)

    try:
        settings = Settings()
    except ConfigError as exc:
        QMessageBox.critical(None, "Configuration error", str(exc))
        return 1

    oauth_service = OAuthService(settings)
    auth_controller = AuthController(oauth_service)
    acc_service = ACCService(token_provider=auth_controller.get_valid_token)
    file_controller = FileController(acc_service, settings)

    window = MainWindow(auth_controller, file_controller)
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
