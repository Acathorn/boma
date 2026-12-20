"""Program identity: one random token per program, services hold only token hashes."""

from __future__ import annotations

import hashlib
import json
import secrets
from pathlib import Path

IDENTITIES = ("agent", "runner", "whatsapp", "gmail", "sheets", "approvals", "proxy")


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def generate_token() -> str:
    return secrets.token_urlsafe(32)


def read_token(path: str | Path) -> str:
    token = Path(path).read_text(encoding="utf-8").strip()
    if not token:
        raise ValueError(f"token file {path} is empty")
    return token


def build_registry(tokens: dict[str, str]) -> dict:
    return {"identities": {token_digest(tok): ident for ident, tok in tokens.items()}}


class Registry:
    """Maps a presented token to the identity that owns it, or None."""

    def __init__(self, digests: dict[str, str]):
        self._digests = dict(digests)

    @classmethod
    def from_file(cls, path: str | Path) -> "Registry":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(data["identities"])

    @classmethod
    def from_tokens(cls, tokens: dict[str, str]) -> "Registry":
        return cls(build_registry(tokens)["identities"])

    def identify(self, token: str | None) -> str | None:
        if not token:
            return None
        return self._digests.get(token_digest(token))
