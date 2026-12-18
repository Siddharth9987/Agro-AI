import logging
from typing import Optional
import httpx

from app.core.config import get_settings

logger = logging.getLogger("agroai.storage")
settings = get_settings()


class SupabaseStorageError(Exception):
    """Raised when Supabase Storage upload or download fails."""


def _auth_headers() -> dict:
    return {
        "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}",
        "apikey": settings.SUPABASE_SERVICE_ROLE_KEY,
    }


def ensure_private_bucket() -> None:
    """Create the private bucket if it does not exist yet (best-effort)."""
    if not settings.is_supabase_storage_configured:
        return
    bucket = settings.SUPABASE_STORAGE_BUCKET
    base = settings.SUPABASE_URL.rstrip("/")
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(f"{base}/storage/v1/bucket/{bucket}", headers=_auth_headers())
            if resp.status_code == 200:
                return
            create_resp = client.post(
                f"{base}/storage/v1/bucket",
                headers={**_auth_headers(), "Content-Type": "application/json"},
                json={"id": bucket, "name": bucket, "public": False},
            )
            if create_resp.status_code in (200, 201):
                logger.info("Created private Supabase Storage bucket '%s'.", bucket)
    except Exception as exc:
        logger.warning("Bucket check/create skipped: %s", exc)


def upload_object_to_storage(object_path: str, data: bytes, content_type: str = "application/octet-stream") -> str:
    """Upload arbitrary bytes (images, PDFs, CSVs) to the private Supabase Storage bucket."""
    if not settings.is_supabase_storage_configured:
        raise SupabaseStorageError("Supabase Storage is not configured.")

    ensure_private_bucket()
    bucket = settings.SUPABASE_STORAGE_BUCKET
    base = settings.SUPABASE_URL.rstrip("/")
    url = f"{base}/storage/v1/object/{bucket}/{object_path}"

    try:
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(
                url,
                headers={
                    **_auth_headers(),
                    "Content-Type": content_type,
                    "x-upsert": "true",
                },
                content=data,
            )
        if resp.status_code not in (200, 201):
            raise SupabaseStorageError(
                f"Storage upload failed ({resp.status_code}): {resp.text[:200]}"
            )
        return object_path
    except SupabaseStorageError:
        raise
    except Exception as exc:
        raise SupabaseStorageError(f"Storage upload error: {exc}") from exc


def download_object_from_storage(object_path: str) -> bytes:
    """Download object bytes from the private Supabase Storage bucket."""
    return download_pdf_from_storage(object_path)


def upload_pdf_to_storage(object_path: str, data: bytes) -> str:
    """Upload PDF bytes to the private Supabase Storage bucket."""
    return upload_object_to_storage(object_path, data, content_type="application/pdf")


def download_pdf_from_storage(object_path: str) -> bytes:
    """Download PDF bytes from the private Supabase Storage bucket."""
    if not settings.is_supabase_storage_configured:
        raise SupabaseStorageError("Supabase Storage is not configured.")

    bucket = settings.SUPABASE_STORAGE_BUCKET
    base = settings.SUPABASE_URL.rstrip("/")
    url = f"{base}/storage/v1/object/authenticated/{bucket}/{object_path}"

    try:
        with httpx.Client(timeout=30.0) as client:
            resp = client.get(url, headers=_auth_headers())
        if resp.status_code != 200:
            raise SupabaseStorageError(
                f"Storage download failed ({resp.status_code})."
            )
        return resp.content
    except SupabaseStorageError:
        raise
    except Exception as exc:
        raise SupabaseStorageError(f"Storage download error: {exc}") from exc
