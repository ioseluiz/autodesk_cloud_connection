from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv


class ConfigError(Exception):
    pass


class Settings:
    def __init__(self, env_file: str | Path | None = None) -> None:
        if env_file is None:
            env_file = Path(__file__).resolve().parents[2] / ".env"
        load_dotenv(dotenv_path=env_file, override=False)

        self._client_id = self._require("APS_CLIENT_ID")
        # Optional: only present for confidential clients (Traditional Web App).
        # Public clients (Desktop / Mobile / SPA) use PKCE and have no secret.
        self._client_secret = os.getenv("APS_CLIENT_SECRET", "").strip()
        self._callback_url = self._require("APS_CALLBACK_URL")
        self._scopes = os.getenv("APS_SCOPES", "data:read account:read").strip()
        self._hub_id = self._require("ACC_HUB_ID")
        self._project_id = self._normalize_project_id(self._require("ACC_PROJECT_ID"))
        self._folder_id = self._require("ACC_FOLDER_ID")

    @staticmethod
    def _require(key: str) -> str:
        value = os.getenv(key, "").strip()
        if not value:
            raise ConfigError(
                f"Missing required environment variable: {key}. "
                "Copy .env.example to .env and fill in the values."
            )
        return value

    @staticmethod
    def _normalize_project_id(raw: str) -> str:
        # ACC / BIM 360 project IDs are prefixed with "b." in the Data Management API.
        return raw if raw.startswith("b.") else f"b.{raw}"

    @property
    def client_id(self) -> str:
        return self._client_id

    @property
    def client_secret(self) -> str:
        return self._client_secret

    @property
    def callback_url(self) -> str:
        return self._callback_url

    @property
    def scopes(self) -> str:
        return self._scopes

    @property
    def hub_id(self) -> str:
        return self._hub_id

    @property
    def project_id(self) -> str:
        return self._project_id

    @property
    def folder_id(self) -> str:
        return self._folder_id
