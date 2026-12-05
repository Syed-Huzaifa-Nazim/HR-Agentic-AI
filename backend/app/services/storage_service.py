from __future__ import annotations

from pathlib import Path
from typing import Optional

import httpx

from app.core.config import Settings, get_settings
from app.core.errors import AppError


class StorageService:
    """Private resume storage via Supabase Storage REST API, with local fallback in dev/tests."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self.settings = settings or get_settings()

    @property
    def _use_supabase(self) -> bool:
        return bool(
            self.settings.SUPABASE_SERVICE_ROLE_KEY
            and self.settings.SUPABASE_URL
            and "example.supabase.co" not in self.settings.SUPABASE_URL
        )

    def _local_path(self, storage_path: str) -> Path:
        base = Path(self.settings.LOCAL_STORAGE_DIR).resolve()
        target = (base / storage_path).resolve()
        if not str(target).startswith(str(base)):
            raise AppError("Invalid storage path", status_code=400, code="VALIDATION_ERROR")
        return target

    def upload_bytes(self, storage_path: str, data: bytes, content_type: str) -> None:
        if self._use_supabase:
            url = f"{self.settings.SUPABASE_URL.rstrip('/')}/storage/v1/object/{self.settings.SUPABASE_STORAGE_BUCKET}/{storage_path}"
            headers = {
                "Authorization": f"Bearer {self.settings.SUPABASE_SERVICE_ROLE_KEY}",
                "apikey": self.settings.SUPABASE_SERVICE_ROLE_KEY,
                "Content-Type": content_type,
                "x-upsert": "true",
            }
            with httpx.Client(timeout=20) as client:
                resp = client.post(url, headers=headers, content=data)
            if resp.status_code >= 400:
                raise AppError(f"Storage upload failed ({resp.status_code})", status_code=502, code="STORAGE_ERROR")
            return

        target = self._local_path(storage_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    def download_bytes(self, storage_path: str) -> bytes:
        if self._use_supabase:
            url = f"{self.settings.SUPABASE_URL.rstrip('/')}/storage/v1/object/{self.settings.SUPABASE_STORAGE_BUCKET}/{storage_path}"
            headers = {
                "Authorization": f"Bearer {self.settings.SUPABASE_SERVICE_ROLE_KEY}",
                "apikey": self.settings.SUPABASE_SERVICE_ROLE_KEY,
            }
            with httpx.Client(timeout=20) as client:
                resp = client.get(url, headers=headers)
            if resp.status_code >= 400:
                raise AppError("Failed to download stored resume", status_code=502, code="STORAGE_ERROR")
            return resp.content

        target = self._local_path(storage_path)
        if not target.exists():
            raise AppError("Stored resume file not found", status_code=404, code="NOT_FOUND")
        return target.read_bytes()

    def create_signed_url(self, storage_path: str, expires_in: int = 60) -> str:
        if self._use_supabase:
            url = f"{self.settings.SUPABASE_URL.rstrip('/')}/storage/v1/object/sign/{self.settings.SUPABASE_STORAGE_BUCKET}/{storage_path}"
            headers = {
                "Authorization": f"Bearer {self.settings.SUPABASE_SERVICE_ROLE_KEY}",
                "apikey": self.settings.SUPABASE_SERVICE_ROLE_KEY,
            }
            with httpx.Client(timeout=15) as client:
                resp = client.post(url, headers=headers, json={"expiresIn": expires_in})
            if resp.status_code >= 400:
                raise AppError("Could not generate signed URL", status_code=502, code="STORAGE_ERROR")
            signed = resp.json().get("signedURL") or ""
            return f"{self.settings.SUPABASE_URL.rstrip('/')}/storage/v1{signed}"

        return f"/api/resumes/local-download?path={storage_path}"

    def delete_object(self, storage_path: str) -> None:
        if self._use_supabase:
            url = f"{self.settings.SUPABASE_URL.rstrip('/')}/storage/v1/object/{self.settings.SUPABASE_STORAGE_BUCKET}"
            headers = {
                "Authorization": f"Bearer {self.settings.SUPABASE_SERVICE_ROLE_KEY}",
                "apikey": self.settings.SUPABASE_SERVICE_ROLE_KEY,
            }
            with httpx.Client(timeout=15) as client:
                client.request("DELETE", url, headers=headers, json={"prefixes": [storage_path]})
            return

        target = self._local_path(storage_path)
        if target.exists():
            target.unlink()
