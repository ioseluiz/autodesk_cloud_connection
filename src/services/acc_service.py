from __future__ import annotations

import os
from typing import Callable

import requests

from src.models.file_item import FileItem
from src.models.token import Token


APS_BASE = "https://developer.api.autodesk.com"


class ACCError(Exception):
    pass


TokenProvider = Callable[[], Token]


class ACCService:
    def __init__(self, token_provider: TokenProvider) -> None:
        self._token_provider = token_provider

    def list_folder_contents(self, project_id: str, folder_id: str) -> list[FileItem]:
        url = f"{APS_BASE}/data/v1/projects/{project_id}/folders/{folder_id}/contents"
        params = {
            "filter[type]": "items",
            "page[limit]": 200,
        }
        files: list[FileItem] = []

        while url:
            payload = self._get(url, params=params)
            included_index = self._index_included(payload.get("included", []))
            for entry in payload.get("data", []):
                if entry.get("type") != "items":
                    continue
                files.append(self._to_file_item(entry, included_index))

            next_link = payload.get("links", {}).get("next", {}).get("href")
            url = next_link
            params = None  # next link already carries the query string

        return files

    def _get(self, url: str, params: dict | None = None) -> dict:
        token = self._token_provider()
        headers = {
            "Authorization": f"Bearer {token.access_token}",
            "Accept": "application/vnd.api+json",
        }
        response = requests.get(url, headers=headers, params=params, timeout=30)
        if response.status_code != 200:
            raise ACCError(
                f"Autodesk API GET {url} returned {response.status_code}: {response.text}"
            )
        return response.json()

    @staticmethod
    def _index_included(included: list[dict]) -> dict[tuple[str, str], dict]:
        return {(entry.get("type", ""), entry.get("id", "")): entry for entry in included}

    def _to_file_item(self, entry: dict, included_index: dict[tuple[str, str], dict]) -> FileItem:
        item_id = entry.get("id", "")
        attributes = entry.get("attributes", {}) or {}
        display_name = attributes.get("displayName") or attributes.get("name") or "(unnamed)"

        tip_ref = (
            entry.get("relationships", {})
            .get("tip", {})
            .get("data")
        )
        tip_version = None
        if tip_ref:
            tip_version = included_index.get((tip_ref.get("type", ""), tip_ref.get("id", "")))

        size: int | None = None
        last_modified = ""
        modified_by = ""
        version_number: int | None = None
        file_type = os.path.splitext(display_name)[1].lstrip(".").lower()

        if tip_version is not None:
            va = tip_version.get("attributes", {}) or {}
            size = va.get("storageSize")
            last_modified = va.get("lastModifiedTime", "") or va.get("createTime", "")
            modified_by = (
                va.get("lastModifiedUserName")
                or va.get("createUserName")
                or ""
            )
            version_number = va.get("versionNumber")
            if not file_type:
                file_type = (va.get("fileType") or "").lower()

        return FileItem(
            item_id=item_id,
            name=display_name,
            file_type=file_type,
            size=size,
            last_modified=last_modified,
            modified_by=modified_by,
            version=version_number,
        )
