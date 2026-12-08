"""Input validation helpers for uploaded screenshots and bug descriptions."""

import io
from typing import Any
from PIL import Image, UnidentifiedImageError

ALLOWED_EXTENSIONS = ("png", "jpg", "jpeg", "webp")
ALLOWED_PIL_FORMATS = {"PNG", "JPEG", "WEBP"}
MAX_FILE_SIZE_MB = 10
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024
MIN_DESCRIPTION_LENGTH = 5
MAX_AI_IMAGE_DIMENSION = 1600


def _read_uploaded_bytes(uploaded_file: Any) -> bytes:
    """Read raw bytes from a Streamlit UploadedFile or standard file-like object."""
    if hasattr(uploaded_file, "getvalue"):
        return uploaded_file.getvalue()

    if hasattr(uploaded_file, "seek"):
        uploaded_file.seek(0)
    data = uploaded_file.read()
    if hasattr(uploaded_file, "seek"):
        uploaded_file.seek(0)
    return data


def validate_screenshot(uploaded_file: Any) -> tuple[Image.Image | None, str | None]:
    """Validate an uploaded screenshot and return `(image, error_message)`."""
    if uploaded_file is None:
        return None, "Please upload a screenshot (PNG, JPG, JPEG, or WEBP)."

    raw_bytes = _read_uploaded_bytes(uploaded_file)
    if not raw_bytes:
        return None, "The uploaded file is empty. Please choose a valid screenshot."

    if len(raw_bytes) > MAX_FILE_SIZE_BYTES:
        size_mb = len(raw_bytes) / (1024 * 1024)
        return (
            None,
            f"Screenshot is too large ({size_mb:.1f} MB). Please upload an image under {MAX_FILE_SIZE_MB} MB.",
        )

    try:
        with Image.open(io.BytesIO(raw_bytes)) as probe:
            image_format = probe.format
            probe.verify()

        if image_format not in ALLOWED_PIL_FORMATS:
            return (
                None,
                f"Unsupported image format ({image_format or 'unknown'}). Please upload a PNG, JPG, or WEBP image.",
            )

        with Image.open(io.BytesIO(raw_bytes)) as reopened:
            image = reopened.copy()

        return image, None
    except (UnidentifiedImageError, OSError):
        return (
            None,
            "Could not read this file as an image. Please upload a valid PNG, JPG, or WEBP screenshot.",
        )


def validate_bug_description(description: str) -> tuple[str | None, str | None]:
    """Validate the user's bug description and return `(cleaned_text, error_message)`."""
    cleaned = (description or "").strip()
    if not cleaned:
        return None, "Please enter a short description of the bug."

    if len(cleaned) < MIN_DESCRIPTION_LENGTH:
        return (
            None,
            f"Please enter at least {MIN_DESCRIPTION_LENGTH} characters describing what went wrong.",
        )

    return cleaned, None


def prepare_image_for_ai(
    image: Image.Image,
    max_dimension: int = MAX_AI_IMAGE_DIMENSION,
) -> tuple[bytes, str]:
    """Resize large screenshots in memory and encode them as crisp PNG bytes."""
    prepared = image.copy()

    # Downscale oversized screenshots so uploads stay fast while keeping UI text legible.
    width, height = prepared.size
    if max(width, height) > max_dimension:
        prepared.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)

    if prepared.mode not in ("RGB", "RGBA"):
        prepared = prepared.convert("RGBA" if "A" in prepared.getbands() else "RGB")

    output = io.BytesIO()
    prepared.save(output, format="PNG", optimize=True)
    return output.getvalue(), "image/png"
