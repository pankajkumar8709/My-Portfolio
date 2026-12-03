from io import BytesIO
from pathlib import Path
from uuid import uuid4

import pypdfium2 as pdfium
from fastapi import HTTPException, UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError
from starlette.concurrency import run_in_threadpool

from app.core.config import get_settings

MAX_BYTES = 5 * 1024 * 1024
IMAGE_TYPES = {"PNG": ".png", "JPEG": ".jpg", "WEBP": ".webp"}
PDF_MAGIC = b"%PDF-"
# Certificates are converted to one WebP so the site can show them in a popup on any device.
MEDIA_MAX_WIDTH = 1800
MEDIA_MAX_HEIGHT = 16000  # WebP allows at most 16383 pixels per side
MAX_PDF_PAGES = 10
MEDIA_ERROR = "Upload must be a PNG, JPEG, WebP, or PDF"


def image_extension(content: bytes, message: str = "Image must be a valid PNG, JPEG, or WebP") -> str:
    try:
        with Image.open(BytesIO(content)) as image:
            image.verify()
            image_format = image.format
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise HTTPException(status_code=400, detail=message) from None
    if image_format not in IMAGE_TYPES:
        raise HTTPException(status_code=400, detail=message)
    return IMAGE_TYPES[image_format]


def check_pdf(content: bytes) -> None:
    """Reject files that start like a PDF but cannot be opened as one."""
    try:
        document = pdfium.PdfDocument(content)
    except pdfium.PdfiumError:
        raise HTTPException(status_code=400, detail="Resume must be a valid PDF") from None
    try:
        if len(document) == 0:
            raise HTTPException(status_code=400, detail="Resume PDF has no pages")
    finally:
        document.close()


def render_pdf(content: bytes) -> Image.Image:
    """Render up to MAX_PDF_PAGES pages and stack them into one tall image."""
    try:
        document = pdfium.PdfDocument(content)
    except pdfium.PdfiumError:
        raise HTTPException(status_code=400, detail="PDF could not be read") from None
    try:
        pages: list[Image.Image] = []
        height = 0
        for index in range(min(len(document), MAX_PDF_PAGES)):
            page = document[index]
            scale = min(4.0, MEDIA_MAX_WIDTH / max(page.get_width(), 1))
            rendered = page.render(scale=scale).to_pil().convert("RGB")
            if pages and height + rendered.height > MEDIA_MAX_HEIGHT:
                break
            pages.append(rendered)
            height += rendered.height
    except pdfium.PdfiumError:
        raise HTTPException(status_code=400, detail="PDF could not be read") from None
    finally:
        document.close()
    if not pages:
        raise HTTPException(status_code=400, detail="PDF has no pages")
    sheet = Image.new("RGB", (max(page.width for page in pages), height), "white")
    top = 0
    for page in pages:
        sheet.paste(page, (0, top))
        top += page.height
    return sheet


def media_to_webp(content: bytes) -> bytes:
    """Convert an uploaded PNG, JPEG, WebP or PDF to a single WebP image."""
    if content.startswith(PDF_MAGIC):
        image = render_pdf(content)
    else:
        image_extension(content, MEDIA_ERROR)
        try:
            with Image.open(BytesIO(content)) as source:
                image = ImageOps.exif_transpose(source)
                image.load()
        except (OSError, Image.DecompressionBombError):
            raise HTTPException(status_code=400, detail=MEDIA_ERROR) from None
    if image.width > MEDIA_MAX_WIDTH:
        image = image.resize((MEDIA_MAX_WIDTH, round(image.height * MEDIA_MAX_WIDTH / image.width)), Image.Resampling.LANCZOS)
    if image.height > MEDIA_MAX_HEIGHT:
        image = image.resize((round(image.width * MEDIA_MAX_HEIGHT / image.height), MEDIA_MAX_HEIGHT), Image.Resampling.LANCZOS)
    image = image.convert("RGBA" if "A" in image.getbands() else "RGB")
    output = BytesIO()
    image.save(output, format="WEBP", quality=88)
    return output.getvalue()

async def save_upload(file: UploadFile, kind: str) -> str:
    content = await file.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="File must be no larger than 5 MB")
    directory = get_settings().upload_path
    directory.mkdir(parents=True, exist_ok=True)
    if kind == "resume":
        if not content.startswith(PDF_MAGIC):
            raise HTTPException(status_code=400, detail="Resume must be a valid PDF")
        await run_in_threadpool(check_pdf, content)
        extension = ".pdf"
    elif kind == "image":
        extension = image_extension(content)
    elif kind == "media":
        content = await run_in_threadpool(media_to_webp, content)
        extension = ".webp"
    else:
        raise HTTPException(status_code=400, detail="Kind must be image, media or resume")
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

