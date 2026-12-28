import re

import pytest

from photos import (
    MAX_PHOTO_BYTES,
    PhotoError,
    delete_photo_file,
    detect_image_type,
    is_safe_filename,
    save_photo,
    validate_photo_bytes,
)


PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16
JPEG_BYTES = b"\xff\xd8\xff\xe0" + b"\x00" * 16
GIF_BYTES = b"GIF89a" + b"\x00" * 16
WEBP_BYTES = b"RIFF\x18\x00\x00\x00WEBP" + b"\x00" * 12


def test_detect_image_type_accepts_real_signatures():
    assert detect_image_type(JPEG_BYTES) == ("jpg", "image/jpeg")
    assert detect_image_type(PNG_BYTES) == ("png", "image/png")
    assert detect_image_type(GIF_BYTES) == ("gif", "image/gif")
    assert detect_image_type(WEBP_BYTES) == ("webp", "image/webp")


def test_detect_image_type_rejects_non_images():
    assert detect_image_type(b"not an image") is None
    assert detect_image_type(b"<svg></svg>") is None
    assert detect_image_type(b"<html>hi</html>") is None


def test_validate_photo_bytes_rejects_empty_and_fake():
    with pytest.raises(PhotoError, match="empty"):
        validate_photo_bytes(b"")

    with pytest.raises(PhotoError, match="JPEG, PNG, GIF, or WebP"):
        validate_photo_bytes(b"fake image renamed to .jpg")


def test_validate_photo_bytes_enforces_size_limit():
    oversized = PNG_BYTES + b"\x00" * MAX_PHOTO_BYTES
    with pytest.raises(PhotoError, match="5 MB") as exc:
        validate_photo_bytes(oversized)
    assert exc.value.status_code == 413


def test_save_photo_uses_safe_uuid_filename(tmp_path):
    filename = save_photo(tmp_path, PNG_BYTES)
    assert re.match(r"^[0-9a-f]{32}\.png$", filename)
    assert (tmp_path / filename).read_bytes() == PNG_BYTES


def test_is_safe_filename_blocks_traversal():
    good = "a" * 32 + ".jpg"
    assert is_safe_filename(good) is True
    assert is_safe_filename("../secret.jpg") is False
    assert is_safe_filename("a" * 32 + ".svg") is False
    assert is_safe_filename("my photo.png") is False


def test_delete_photo_file_removes_only_safe_files(tmp_path):
    filename = save_photo(tmp_path, JPEG_BYTES)
    delete_photo_file(tmp_path, filename)
    assert not (tmp_path / filename).exists()

    # Should not raise for missing or unsafe names.
    delete_photo_file(tmp_path, filename)
    delete_photo_file(tmp_path, "../outside.jpg")
