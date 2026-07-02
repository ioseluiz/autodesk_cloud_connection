from __future__ import annotations

import base64
import hashlib
import secrets
import threading
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlencode, urlparse

import requests

from src.config.settings import Settings
from src.models.token import Token


APS_BASE = "https://developer.api.autodesk.com"
AUTHORIZE_URL = f"{APS_BASE}/authentication/v2/authorize"
TOKEN_URL = f"{APS_BASE}/authentication/v2/token"


class OAuthError(Exception):
    pass


@dataclass
class PKCEPair:
    verifier: str
    challenge: str


class _CallbackHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802 (BaseHTTPRequestHandler convention)
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)
        server: _CallbackServer = self.server  # type: ignore[assignment]
        expected_path = urlparse(server.expected_callback_url).path

        if parsed.path != expected_path:
            self.send_response(404)
            self.end_headers()
            return

        if "error" in params:
            server.auth_error = params.get("error_description", params["error"])[0]
            body = b"<h1>Authentication failed.</h1><p>You may close this window.</p>"
        elif "code" in params:
            state = params.get("state", [""])[0]
            if state != server.expected_state:
                server.auth_error = "State mismatch (possible CSRF)."
                body = b"<h1>State mismatch.</h1><p>You may close this window.</p>"
            else:
                server.auth_code = params["code"][0]
                body = b"<h1>Signed in.</h1><p>You may close this window and return to the app.</p>"
        else:
            server.auth_error = "No code returned from Autodesk."
            body = b"<h1>Missing code.</h1><p>You may close this window.</p>"

        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        # Silence default stderr logging.
        return


class _CallbackServer(HTTPServer):
    def __init__(self, address, handler, expected_callback_url: str, expected_state: str) -> None:
        super().__init__(address, handler)
        self.expected_callback_url = expected_callback_url
        self.expected_state = expected_state
        self.auth_code: str | None = None
        self.auth_error: str | None = None


class OAuthService:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    @staticmethod
    def new_state() -> str:
        return secrets.token_urlsafe(24)

    @staticmethod
    def new_pkce_pair() -> PKCEPair:
        verifier = secrets.token_urlsafe(64)
        digest = hashlib.sha256(verifier.encode("ascii")).digest()
        challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
        return PKCEPair(verifier=verifier, challenge=challenge)

    def build_authorize_url(self, state: str, code_challenge: str) -> str:
        params = {
            "response_type": "code",
            "client_id": self._settings.client_id,
            "redirect_uri": self._settings.callback_url,
            "scope": self._settings.scopes,
            "state": state,
            "prompt": "login",
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
        }
        return f"{AUTHORIZE_URL}?{urlencode(params)}"

    def run_callback_server(self, expected_state: str, timeout_seconds: int = 300) -> str:
        parsed = urlparse(self._settings.callback_url)
        host = parsed.hostname or "localhost"
        port = parsed.port or 80

        server = _CallbackServer((host, port), _CallbackHandler,
                                 expected_callback_url=self._settings.callback_url,
                                 expected_state=expected_state)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        try:
            deadline = timeout_seconds
            while deadline > 0 and server.auth_code is None and server.auth_error is None:
                thread.join(timeout=0.5)
                deadline -= 0.5
        finally:
            server.shutdown()
            server.server_close()

        if server.auth_error:
            raise OAuthError(server.auth_error)
        if server.auth_code is None:
            raise OAuthError("Timed out waiting for Autodesk to redirect back.")
        return server.auth_code

    def exchange_code(self, code: str, code_verifier: str) -> Token:
        data = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": self._settings.callback_url,
            "client_id": self._settings.client_id,
            "code_verifier": code_verifier,
        }
        return self._post_token(data)

    def refresh(self, token: Token) -> Token:
        if not token.refresh_token:
            raise OAuthError("No refresh token available; user must log in again.")
        data = {
            "grant_type": "refresh_token",
            "refresh_token": token.refresh_token,
            "client_id": self._settings.client_id,
            "scope": self._settings.scopes,
        }
        return self._post_token(data)

    def _post_token(self, data: dict) -> Token:
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
        }
        # Confidential clients (Traditional Web App) use HTTP Basic with the secret.
        # Public clients (PKCE) send client_id in the body — already in `data`.
        if self._settings.client_secret:
            auth_header = base64.b64encode(
                f"{self._settings.client_id}:{self._settings.client_secret}".encode()
            ).decode()
            headers["Authorization"] = f"Basic {auth_header}"

        response = requests.post(TOKEN_URL, data=data, headers=headers, timeout=30)
        if response.status_code != 200:
            raise OAuthError(
                f"Token endpoint returned {response.status_code}: {response.text}"
            )
        return Token.from_response(response.json())
