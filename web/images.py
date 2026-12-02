import io
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from PIL import Image, ImageOps, UnidentifiedImageError

from config.settings import settings

COVER_IMAGE_SIZE = (1900, 600)
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB

def save_cover_image(upload: UploadFile) -> str:
    """Validate, crop/resize and save an uploaded cover image. Returns its URL path."""
    data = upload.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=status.HTTP_413_CONTENT_TOO_LARGE, detail="Image is too large.")
    try:
        image = Image.open(io.BytesIO(data))
        image.load()
    except (UnidentifiedImageError, OSError):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Upload is not a valid image.")

    # Respect the camera's orientation, then crop to fill the header without distortion
    image = ImageOps.exif_transpose(image)
    image = ImageOps.fit(image.convert("RGB"), COVER_IMAGE_SIZE)

    # Never trust the uploaded file name: generate our own
    filename = f"{uuid.uuid4()}.jpg"
    upload_dir = Path(settings.CONF_IMAGE_UPLOADS_FILE_PATH)
    upload_dir.mkdir(parents=True, exist_ok=True)
    image.save(upload_dir / filename, "JPEG", quality=85)
    return settings.CONF_IMAGE_UPLOADS_CONTEXT_PATH + filename
