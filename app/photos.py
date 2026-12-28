import re
import uuid
from pathlib import Path


MAX_PHOTO_BYTES = 5 * 1024 * 1024  # 5 MB
SAFE_FILENAME_RE = re.compile(r"^[0-9a-f]{32}\.(jpg|png|gif|webp)$")

MIME_EXTENSIONS = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/gif": "gif",
    "image/webp": "webp",
}


class PhotoError(ValueError):
    """Raised when an uploaded image fails validation."""

    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.status_code = status_code


def detect_image_type(data):
    """Return (extension, mime_type) by inspecting file magic bytes, or None."""
    if not isinstance(data, (bytes, bytearray)):
        return None
    if data.startswith(b"\xff\xd8\xff"):
        return ("jpg", "image/jpeg")
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ("png", "image/png")
    if data.startswith(b"GIF87a") or data.startswith(b"GIF89a"):
        return ("gif", "image/gif")
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ("webp", "image/webp")
    return None


def validate_photo_bytes(data, max_bytes=MAX_PHOTO_BYTES):
    if not data:
        raise PhotoError("Photo file is empty.", status_code=400)
    if len(data) > max_bytes:
        raise PhotoError("Photo must be 5 MB or smaller.", status_code=413)
    detected = detect_image_type(data)
    if detected is None:
        raise PhotoError(
            "Only real JPEG, PNG, GIF, or WebP images are allowed.",
            status_code=400,
        )
    return detected


def is_safe_filename(filename):
    return isinstance(filename, str) and bool(SAFE_FILENAME_RE.match(filename))


def save_photo(upload_dir, data, max_bytes=MAX_PHOTO_BYTES):
    ext, _mime = validate_photo_bytes(data, max_bytes=max_bytes)
    folder = Path(upload_dir)
    folder.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}.{ext}"
    (folder / filename).write_bytes(data)
    return filename


def delete_photo_file(upload_dir, filename):
    if not is_safe_filename(filename):
        return
    path = Path(upload_dir) / filename
    try:
        path.unlink()
    except FileNotFoundError:
        pass
