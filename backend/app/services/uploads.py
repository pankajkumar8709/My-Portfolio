from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError

from app.core.config import get_settings

MAX_BYTES = 5 * 1024 * 1024
IMAGE_TYPES = {"PNG": ".png", "JPEG": ".jpg", "WEBP": ".webp"}


async def save_upload(file: UploadFile, kind: str) -> str:
    content = await file.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="File must be no larger than 5 MB")
    directory = get_settings().upload_path
    directory.mkdir(parents=True, exist_ok=True)
    if kind == "resume":
        if not content.startswith(b"%PDF-"):
            raise HTTPException(status_code=400, detail="Resume must be a valid PDF")
        extension = ".pdf"
    elif kind == "image":
        try:
            from io import BytesIO
            with Image.open(BytesIO(content)) as image:
                image.verify()
                image_format = image.format
        except (UnidentifiedImageError, OSError):
            raise HTTPException(status_code=400, detail="Image must be a valid PNG, JPEG, or WebP") from None
        if image_format not in IMAGE_TYPES:
            raise HTTPException(status_code=400, detail="Image must be PNG, JPEG, or WebP")
        extension = IMAGE_TYPES[image_format]
    else:
        raise HTTPException(status_code=400, detail="Kind must be image or resume")
    name = f"{uuid4()}{extension}"
    path = directory / name
    path.write_bytes(content)
    return f"/uploads/{name}"


def upload_path(filename: str) -> Path:
    if Path(filename).name != filename:
        raise HTTPException(status_code=404, detail="File not found")
    path = get_settings().upload_path / filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    return path
