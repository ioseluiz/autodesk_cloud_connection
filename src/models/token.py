from __future__ import annotations

import time
from dataclasses import dataclass


@dataclass
class Token:
    access_token: str
    refresh_token: str
    expires_at: float  # unix timestamp
    token_type: str = "Bearer"

    @classmethod
    def from_response(cls, payload: dict) -> "Token":
        expires_in = int(payload.get("expires_in", 3600))
        return cls(
            access_token=payload["access_token"],
            refresh_token=payload.get("refresh_token", ""),
            expires_at=time.time() + expires_in - 60,  # 60s safety margin
            token_type=payload.get("token_type", "Bearer"),
        )

    def is_expired(self) -> bool:
        return time.time() >= self.expires_at
