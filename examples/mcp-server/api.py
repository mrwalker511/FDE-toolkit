"""Read-only access to one web API, limited to the paths you allow.

The model chooses the path, so it is checked here, not in the prompt.
"""
import os
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import httpx2  # the HTTP library FastMCP 4 uses
from fastmcp.exceptions import ToolError

MAX_BYTES = 50_000


def _read_token(file: str) -> str:
    path = Path(file).expanduser()
    if not path.is_file():
        raise ValueError(f"No API key file at {path}")
    if os.name == "posix" and path.stat().st_mode & 0o077:
        raise ValueError(f'Other users can read {path}. Run: chmod 600 "{path}"')
    token = path.read_text(encoding="utf-8").strip()
    if not token:
        raise ValueError(f"{path} is empty")
    return token


class Api:
    def __init__(
        self,
        url: str,
        allowed_paths: list[str],
        token_file: str | None = None,
        token_header: str | None = None,
        timeout_seconds: float = 15,
    ) -> None:
        parts = urlsplit(url)
        if parts.username or parts.password:
            raise ValueError("Take the login out of api.url and use api.token_file.")
        if not parts.hostname or parts.scheme not in ("http", "https"):
            raise ValueError("api.url must start with https://")
        if token_file and parts.scheme == "http" and parts.hostname not in ("localhost", "127.0.0.1", "::1"):
            raise ValueError("api.url must use https, or the API key is sent unprotected.")
        if not allowed_paths or not all(p.startswith("/") for p in allowed_paths):
            raise ValueError('api.allowed_paths needs at least one path, each starting with "/".')
        self.allowed = [p.rstrip("/") for p in allowed_paths]
        self.token = _read_token(token_file) if token_file else None
        headers = {"Accept": "application/json"}
        if self.token:
            headers[token_header or "Authorization"] = self.token if token_header else f"Bearer {self.token}"
        # Redirects are not followed: they could lead outside the allowed paths.
        self.client = httpx2.Client(
            base_url=url, headers=headers, timeout=timeout_seconds, follow_redirects=False
        )

    def _check(self, path: str) -> None:
        # No "%", "\" or "..", so the server cannot read the path differently from us.
        plain = re.fullmatch(r"(/[\w.~:@+,=-]+)+/?", path, re.ASCII)
        if not plain or {".", ".."} & set(path.split("/")):
            raise ToolError(f"Not a plain path: {path}. Put filters in params, not in the path.")
        if not any(path == p or path.startswith(p + "/") for p in self.allowed):
            raise ToolError(f"Not allowed: {path}. Allowed paths: {', '.join(p or '/' for p in self.allowed)}")

    def get(self, path: str, params: dict[str, str] | None = None) -> dict[str, Any]:
        self._check(path)
        body = b""
        try:
            with self.client.stream("GET", path, params=params) as response:
                for chunk in response.iter_bytes():
                    body += chunk
                    if len(body) > MAX_BYTES:
                        break
        except httpx2.TimeoutException:
            raise ToolError("The API took too long to answer.") from None
        except httpx2.HTTPError as error:
            raise ToolError(f"Could not reach the API: {error}") from None
        text = body.decode("utf-8", errors="replace")
        if self.token:  # hide the key before cutting, so half of it cannot slip through
            text = text.replace(self.token, "[hidden]")
        # An error status is returned, not raised, so the model can read the reason.
        return {"status": response.status_code, "body": text[:MAX_BYTES], "cut_short": len(body) > MAX_BYTES}
