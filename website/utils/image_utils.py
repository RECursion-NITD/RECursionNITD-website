from __future__ import annotations

import os
import sys
from io import BytesIO
from pathlib import Path

from django.core.files.base import ContentFile
from django.core.files.uploadedfile import InMemoryUploadedFile, TemporaryUploadedFile
from PIL import Image, ImageOps


def _is_new_upload(field_file) -> bool:
    """Return True only when the ImageField holds a newly uploaded or uncommitted file."""
    if not field_file:
        return False
    if not getattr(field_file, "_committed", True):
        return True
    try:
        raw_file = field_file.file
    except Exception:
        return False
    return isinstance(raw_file, (InMemoryUploadedFile, TemporaryUploadedFile, ContentFile))


def _delete_previous_file(instance, field_name: str) -> None:
    """Delete the old file on disk before saving a new upload to prevent _XXXXXXX duplicates."""
    if not instance.pk:
        return
    model_cls = instance.__class__
    try:
        old = model_cls.objects.get(pk=instance.pk)
    except model_cls.DoesNotExist:
        return
    old_field = getattr(old, field_name, None)
    if old_field and old_field.name:
        storage = old_field.storage
        if storage.exists(old_field.name):
            storage.delete(old_field.name)


def encode_webp_bytes(src_file, *, max_dim: int = 1200, quality: int = 85) -> BytesIO | None:
    """
    Open an image file-like object or path, resize within (max_dim, max_dim),
    and return a BytesIO buffer encoded as WebP. Returns None for animated images
    or files Pillow cannot decode.
    """
    try:
        if hasattr(src_file, "seek"):
            src_file.seek(0)
        with Image.open(src_file) as im:
            # Preserve animated multi-frame images (e.g. animated GIFs) as-is.
            if getattr(im, "is_animated", False) and getattr(im, "n_frames", 1) > 1:
                if hasattr(src_file, "seek"):
                    src_file.seek(0)
                return None

            im = ImageOps.exif_transpose(im)
            im.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
            if im.mode not in ("RGB", "RGBA"):
                im = im.convert("RGBA" if "A" in im.getbands() else "RGB")

            output = BytesIO()
            im.save(output, format="WEBP", quality=quality, method=6)
            output.seek(0)
            return output
    except Exception:
        if hasattr(src_file, "seek"):
            src_file.seek(0)
        return None


def process_image_upload(
    instance,
    field_name: str,
    *,
    max_dim: int = 1200,
    quality: int = 85,
    stable_stem: str | None = None,
) -> None:
    """
    Resize and convert a newly uploaded image field to WebP before saving.

    No-ops when the field already references a committed file on disk so unrelated
    model saves (e.g. User post_save signals) never re-process existing images.
    """
    field_file = getattr(instance, field_name, None)
    if not _is_new_upload(field_file):
        return

    _delete_previous_file(instance, field_name)

    output = encode_webp_bytes(field_file.file, max_dim=max_dim, quality=quality)
    if output is None:
        return

    stem = stable_stem or Path(field_file.name or "image").stem
    filename = f"{stem}.webp"
    size = output.getbuffer().nbytes
    setattr(
        instance,
        field_name,
        InMemoryUploadedFile(output, "ImageField", filename, "image/webp", size, None),
    )


def build_upload_path(subdir: str, stem: str) -> str:
    """Build a storage path ending in .webp."""
    return os.path.join(subdir, f"{stem}.webp") if subdir else f"{stem}.webp"
