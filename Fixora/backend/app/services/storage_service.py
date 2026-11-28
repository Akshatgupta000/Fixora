"""
Configurable file storage service for feedback image attachments.

In local development, images are validated and written to `settings.UPLOAD_DIR`
(e.g. `uploads/feedback/<uuid>.<ext>`) and served under `settings.UPLOAD_BASE_URL`.

For production deployments (S3, GCS, Azure Blob), swap `save_feedback_image`
to stream validated bytes to object storage and return the resulting CDN/object URL.
"""

from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}
EXTENSION_BY_MIME = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}


def _detect_image_mime(data: bytes) -> str | None:
    """Inspect magic bytes so non-image files disguised with image extensions are rejected."""
    if len(data) < 12:
        return None
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def get_upload_root() -> Path:
    settings = get_settings()
    root = Path(settings.UPLOAD_DIR).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


async def save_feedback_image(upload: UploadFile) -> str:
    """Validate and persist an uploaded feedback image, returning its public URL path."""
    settings = get_settings()
    filename = Path(upload.filename or "").name
    ext = Path(filename).suffix.lower()

    if ext and ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Unsupported image format. Please upload a JPG, JPEG, PNG, or WebP image.",
        )

    if upload.content_type and upload.content_type.lower() not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Unsupported image content type. Allowed types: JPG, PNG, WebP.",
        )

    max_bytes = settings.MAX_IMAGE_UPLOAD_BYTES
    data = await upload.read(max_bytes + 1)
    if not data:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Uploaded image file is empty.",
        )
    if len(data) > max_bytes:
        max_mb = round(max_bytes / (1024 * 1024), 1)
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"Image exceeds the maximum allowed size of {max_mb} MB.",
        )

    detected_mime = _detect_image_mime(data)
    if not detected_mime:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Invalid image file. Only genuine JPG, PNG, and WebP images are accepted.",
        )

    safe_ext = EXTENSION_BY_MIME[detected_mime]
    upload_root = get_upload_root()
    feedback_dir = (upload_root / "feedback").resolve()
    try:
        feedback_dir.mkdir(parents=True, exist_ok=True)

        target_name = f"{uuid4().hex}{safe_ext}"
        target_path = (feedback_dir / target_name).resolve()
        if not target_path.is_relative_to(feedback_dir):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid upload path.")

        target_path.write_bytes(data)
    except HTTPException:
        raise
    except OSError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to store uploaded image on server.",
        ) from exc

    base_url = settings.UPLOAD_BASE_URL.rstrip("/")
    return f"{base_url}/feedback/{target_name}"

