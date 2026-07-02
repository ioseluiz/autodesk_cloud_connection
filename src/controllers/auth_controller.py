from __future__ import annotations

from PyQt6.QtCore import QObject, QThread, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices

from src.models.token import Token
from src.services.oauth_service import OAuthError, OAuthService


class _LoginWorker(QObject):
    finished = pyqtSignal(object, str)  # (Token | None, error_message)

    def __init__(self, oauth_service: OAuthService, state: str, code_verifier: str) -> None:
        super().__init__()
        self._oauth = oauth_service
        self._state = state
        self._code_verifier = code_verifier

    def run(self) -> None:
        try:
            code = self._oauth.run_callback_server(expected_state=self._state)
            token = self._oauth.exchange_code(code, self._code_verifier)
            self.finished.emit(token, "")
        except OAuthError as exc:
            self.finished.emit(None, str(exc))
        except Exception as exc:  # noqa: BLE001
            self.finished.emit(None, f"Unexpected error during login: {exc}")


class AuthController(QObject):
    authenticated = pyqtSignal(object)  # Token
    auth_failed = pyqtSignal(str)

    def __init__(self, oauth_service: OAuthService, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._oauth = oauth_service
        self._token: Token | None = None
        self._thread: QThread | None = None
        self._worker: _LoginWorker | None = None

    def start_login(self) -> None:
        state = self._oauth.new_state()
        pkce = self._oauth.new_pkce_pair()

        self._thread = QThread(self)
        self._worker = _LoginWorker(self._oauth, state, pkce.verifier)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.finished.connect(self._on_login_finished)
        self._worker.finished.connect(self._thread.quit)
        self._worker.finished.connect(self._worker.deleteLater)
        self._thread.finished.connect(self._thread.deleteLater)
        self._thread.start()

        QDesktopServices.openUrl(QUrl(self._oauth.build_authorize_url(state, pkce.challenge)))

    def _on_login_finished(self, token: Token | None, error: str) -> None:
        if token is None:
            self.auth_failed.emit(error)
            return
        self._token = token
        self.authenticated.emit(token)

    def get_valid_token(self) -> Token:
        if self._token is None:
            raise RuntimeError("Not authenticated yet.")
        if self._token.is_expired():
            self._token = self._oauth.refresh(self._token)
        return self._token
