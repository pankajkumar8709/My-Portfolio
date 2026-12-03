"""Where uploaded files live.

The database stores every file as `/uploads/<name>`, whatever the backend:

* LocalStorage keeps files in UPLOAD_DIR (local development and tests).
* SupabaseStorage keeps them in a public Supabase Storage bucket. In production Vercel serves
  `/uploads/<name>` straight from the bucket's public URL, so the browser never hits the API for files.

The service-role key is only used here, on the server. It must never reach the frontend.
"""
import re
from pathlib import Path
from typing import Protocol

import httpx

from app.core.config import Settings, get_settings

# Generated names are UUIDs or cover-<slug>.png; nothing else is ever stored or served.
SAFE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,199}")
CACHE_SECONDS = 86400


class StorageError(RuntimeError):
    """The storage backend could not complete a request."""


def check_name(name: str) -> str:
    if not SAFE_NAME.fullmatch(name) or ".." in name:
        raise ValueError(f"Invalid file name: {name!r}")
    return name


class Storage(Protocol):
    def save(self, name: str, data: bytes, content_type: str) -> None: ...
    def read(self, name: str) -> bytes | None: ...
    def delete(self, names: list[str]) -> None: ...
    def list_names(self) -> list[str]: ...


class LocalStorage:
    def __init__(self, directory: Path) -> None:
        self.directory = directory

    def save(self, name: str, data: bytes, content_type: str) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        (self.directory / check_name(name)).write_bytes(data)

    def read(self, name: str) -> bytes | None:
        path = self.directory / check_name(name)
        return path.read_bytes() if path.is_file() else None

    def delete(self, names: list[str]) -> None:
        for name in names:
            (self.directory / check_name(name)).unlink(missing_ok=True)

    def list_names(self) -> list[str]:
        if not self.directory.is_dir():
            return []
        return sorted(p.name for p in self.directory.iterdir() if p.is_file() and SAFE_NAME.fullmatch(p.name))


class SupabaseStorage:
    """Minimal client for the Supabase Storage REST API (https://supabase.com/docs/reference/api)."""

    def __init__(self, url: str, service_key: str, bucket: str, transport: httpx.BaseTransport | None = None) -> None:
        self.base = f"{url.rstrip('/')}/storage/v1"
        self.bucket = bucket
        self.client = httpx.Client(
            timeout=httpx.Timeout(30.0, connect=10.0),
            headers={"Authorization": f"Bearer {service_key}", "apikey": service_key},
            transport=transport,
        )

    def public_url(self, name: str) -> str:
        return f"{self.base}/object/public/{self.bucket}/{check_name(name)}"

    def _request(self, method: str, path: str, **kwargs: object) -> httpx.Response:
        try:
            response = self.client.request(method, f"{self.base}{path}", **kwargs)  # type: ignore[arg-type]
        except httpx.HTTPError as error:
            raise StorageError(f"Storage request failed: {type(error).__name__}") from None
        return response

    @staticmethod
    def _fail(response: httpx.Response, action: str) -> None:
        # Supabase error bodies do not contain the key, but keep them short in logs anyway.
        raise StorageError(f"Could not {action} (HTTP {response.status_code}): {response.text[:200]}")

    def save(self, name: str, data: bytes, content_type: str) -> None:
        response = self._request(
            "POST", f"/object/{self.bucket}/{check_name(name)}", content=data,
            headers={"Content-Type": content_type, "x-upsert": "true", "cache-control": f"max-age={CACHE_SECONDS}"},
        )
        if response.status_code not in (200, 201):
            self._fail(response, f"upload {name}")

    def read(self, name: str) -> bytes | None:
        response = self._request("GET", f"/object/{self.bucket}/{check_name(name)}")
        if response.status_code in (400, 404):
            return None
        if response.status_code != 200:
            self._fail(response, f"download {name}")
        return response.content

    def delete(self, names: list[str]) -> None:
        if not names:
            return
        response = self._request("DELETE", f"/object/{self.bucket}", json={"prefixes": [check_name(n) for n in names]})
        if response.status_code != 200:
            self._fail(response, "delete files")

    def list_names(self) -> list[str]:
        names: list[str] = []
        offset = 0
        while True:
            response = self._request("POST", f"/object/list/{self.bucket}",
                                     json={"prefix": "", "limit": 1000, "offset": offset, "sortBy": {"column": "name", "order": "asc"}})
            if response.status_code != 200:
                self._fail(response, "list files")
            page = [item["name"] for item in response.json() if item.get("id") and SAFE_NAME.fullmatch(item.get("name", ""))]
            names.extend(page)
            if len(response.json()) < 1000:
                return names
            offset += 1000

    def ensure_bucket(self, max_bytes: int, mime_types: list[str]) -> bool:
        """Create the public bucket if it does not exist. Returns True when it was created."""
        response = self._request("GET", f"/bucket/{self.bucket}")
        if response.status_code == 200:
            return False
        response = self._request("POST", "/bucket", json={
            "id": self.bucket, "name": self.bucket, "public": True,
            "file_size_limit": max_bytes, "allowed_mime_types": mime_types,
        })
        if response.status_code not in (200, 201):
            self._fail(response, f"create bucket {self.bucket}")
        return True


def storage_for(settings: Settings) -> Storage:
    if settings.uses_supabase_storage:
        return SupabaseStorage(settings.supabase_url, settings.supabase_service_role_key, settings.supabase_bucket)
    return LocalStorage(settings.upload_path)


_cached: tuple[tuple[str, str, str, str], Storage] | None = None


def get_storage() -> Storage:
    """Storage for the current settings, reusing one HTTP client while the settings stay the same."""
    global _cached
    settings = get_settings()
    key = (settings.supabase_url, settings.supabase_service_role_key, settings.supabase_bucket, settings.upload_dir)
    if _cached is None or _cached[0] != key:
        _cached = (key, storage_for(settings))
    return _cached[1]
