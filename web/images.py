import io
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from PIL import Image, ImageOps, UnidentifiedImageError

from config.settings import settings

COVER_IMAGE_SIZE = (1900, 600)
PROFILE_IMAGE_SIZE = (128, 128)  # shown at 64x64, sharp on high-resolution screens
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB

def save_image(upload: UploadFile, size: tuple[int, int]) -> str:
    """Validate, crop/resize and save an uploaded image. Returns its URL path."""
    data = upload.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=status.HTTP_413_CONTENT_TOO_LARGE, detail="Image is too large.")
    try:
        image = Image.open(io.BytesIO(data))
        image.load()
    except (UnidentifiedImageError, OSError):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Upload is not a valid image.")

    # Respect the camera's orientation, then crop to fill the size without distortion
    image = ImageOps.exif_transpose(image)
    image = ImageOps.fit(image.convert("RGB"), size)

    # Never trust the uploaded file name: generate our own
    filename = f"{uuid.uuid4()}.jpg"
    upload_dir = Path(settings.CONF_IMAGE_UPLOADS_FILE_PATH)
    upload_dir.mkdir(parents=True, exist_ok=True)
    image.save(upload_dir / filename, "JPEG", quality=85)
    return settings.CONF_IMAGE_UPLOADS_CONTEXT_PATH + filename

def save_cover_image(upload: UploadFile) -> str:
    return save_image(upload, COVER_IMAGE_SIZE)

def save_profile_image(upload: UploadFile) -> str:
    return save_image(upload, PROFILE_IMAGE_SIZE)
