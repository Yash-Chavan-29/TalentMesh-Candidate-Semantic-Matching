"""Lightweight Vercel Blob persistence helper for SQLite on serverless deploys.

No-op during local development or pytest when BLOB_READ_WRITE_TOKEN is unset.
"""

from __future__ import annotations

import logging
import os
import time
from pathlib import Path
from typing import Optional

import httpx

logger = logging.getLogger("talentmesh.blob_sync")

BLOB_KEY = "talentmesh.db"
PUT_ENDPOINT = f"https://blob.vercel-storage.com/{BLOB_KEY}"


def _extract_store_id(token: str) -> Optional[str]:
    # Format: vercel_blob_rw_<store_id>_<secret>
    parts = token.split("_")
    if len(parts) >= 5 and parts[0] == "vercel" and parts[1] == "blob" and parts[2] == "rw":
        return parts[3]
    return None


class BlobSQLiteSync:
    """Syncs the SQLite DB file with a private Vercel Blob store."""

    def __init__(self, local_path: Path, token: Optional[str] = None) -> None:
        self.local_path = Path(local_path)
        self.token = (token if token is not None else os.environ.get("BLOB_READ_WRITE_TOKEN", "")).strip()
        self.store_id = _extract_store_id(self.token) if self.token else None
        self.enabled = bool(self.token and self.store_id)
        self._etag: Optional[str] = None
        self._last_push_monotonic: float = 0.0
        self.last_error: Optional[str] = None
        self.last_pull_status: Optional[int] = None
        self.last_push_status: Optional[int] = None

    @property
    def _get_url(self) -> str:
        # Bypass CDN/edge caching on overwritten SQLite snapshots
        return f"https://{self.store_id}.private.blob.vercel-storage.com/{BLOB_KEY}?_={time.time_ns()}"

    def _auth_headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"}

    def pull_if_newer(self, force: bool = False) -> bool:
        """Download latest SQLite DB from Vercel Blob if changed.

        Returns True if the local file was updated, False otherwise.
        """
        if not self.enabled:
            return False
        # Avoid clobbering a just-written local DB with a briefly stale edge copy
        if self._last_push_monotonic and (time.monotonic() - self._last_push_monotonic) < 2.5 and self.local_path.exists():
            return False
        headers = {
            **self._auth_headers(),
            "Cache-Control": "no-cache, no-store, max-age=0",
            "Pragma": "no-cache",
        }
        if not force and self._etag and self.local_path.exists():
            headers["If-None-Match"] = self._etag
        try:
            with httpx.Client(timeout=15.0, follow_redirects=True) as client:
                resp = client.get(self._get_url, headers=headers)
            self.last_pull_status = resp.status_code
            if resp.status_code == 304:
                self.last_error = None
                return False
            if resp.status_code == 404:
                self.last_error = None
                return False
            if resp.status_code != 200:
                self.last_error = f"GET {resp.status_code}: {resp.text[:200]}"
                logger.warning("Blob pull failed: %s", self.last_error)
                return False
            data = resp.content
            if not data.startswith(b"SQLite format 3\x00"):
                self.last_error = "Downloaded blob is not a valid SQLite database."
                logger.warning(self.last_error)
                return False
            self.local_path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.local_path.with_suffix(".db.tmp")
            tmp.write_bytes(data)
            os.replace(tmp, self.local_path)
            self._etag = resp.headers.get("etag")
            self.last_error = None
            return True
        except Exception as exc:
            self.last_error = str(exc)
            logger.warning("Blob pull error: %s", exc)
            return False

    def push(self) -> bool:
        """Upload local SQLite DB to Vercel Blob (overwrite in place with zero cache)."""
        if not self.enabled or not self.local_path.exists():
            return False
        headers = {
            **self._auth_headers(),
            "x-api-version": "7",
            "x-vercel-blob-access": "private",
            "x-add-random-suffix": "0",
            "x-allow-overwrite": "1",
            "x-cache-control-max-age": "0",
            "Content-Type": "application/octet-stream",
        }
        try:
            data = self.local_path.read_bytes()
            with httpx.Client(timeout=20.0) as client:
                resp = client.put(PUT_ENDPOINT, content=data, headers=headers)
            self.last_push_status = resp.status_code
            if resp.status_code not in (200, 201):
                self.last_error = f"PUT {resp.status_code}: {resp.text[:200]}"
                logger.warning("Blob push failed: %s", self.last_error)
                return False
            # Clear cached etag so subsequent reads verify against the latest blob
            self._etag = None
            self._last_push_monotonic = time.monotonic()
            self.last_error = None
            return True
        except Exception as exc:
            self.last_error = str(exc)
            logger.warning("Blob push error: %s", exc)
            return False
