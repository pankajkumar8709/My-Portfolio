import asyncio
from io import BytesIO
from pathlib import Path

import pytest
from fastapi import HTTPException, UploadFile
from PIL import Image

from app.core.config import get_settings
from app.services.uploads import save_upload


def encoded(image: Image.Image, fmt: str) -> bytes:
    buffer = BytesIO()
    image.convert("RGB").save(buffer, format=fmt)
    return buffer.getvalue()


def pdf_bytes(pages: int = 1) -> bytes:
    sheets = [Image.new("RGB", (600, 400), colour) for colour in ("orange", "teal", "navy")[:pages]]
    buffer = BytesIO()
    sheets[0].save(buffer, format="PDF", save_all=True, append_images=sheets[1:])
    return buffer.getvalue()


def upload(content: bytes, kind: str) -> str:
    return asyncio.run(save_upload(UploadFile(BytesIO(content), filename="file"), kind))


@pytest.fixture(autouse=True)
def upload_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(get_settings(), "upload_dir", str(tmp_path))
    return tmp_path


def stored(path: str, directory: Path) -> Image.Image:
    return Image.open(directory / path.removeprefix("/uploads/"))


@pytest.mark.parametrize("fmt", ["PNG", "JPEG", "WEBP"])
def test_media_converts_every_image_type_to_webp(fmt: str, upload_dir: Path) -> None:
    path = upload(encoded(Image.new("RGB", (40, 30), "orange"), fmt), "media")
    assert path.endswith(".webp")
    with stored(path, upload_dir) as image:
        assert image.format == "WEBP"
        assert image.size == (40, 30)


def test_media_converts_pdf_to_webp(upload_dir: Path) -> None:
    path = upload(pdf_bytes(), "media")
    assert path.endswith(".webp")
    with stored(path, upload_dir) as image:
        assert image.format == "WEBP"
        assert image.width > 0


def test_media_stacks_pdf_pages(upload_dir: Path) -> None:
    with stored(upload(pdf_bytes(1), "media"), upload_dir) as one, stored(upload(pdf_bytes(3), "media"), upload_dir) as three:
        assert three.height > one.height * 2


def test_media_shrinks_wide_images(upload_dir: Path) -> None:
    path = upload(encoded(Image.new("RGB", (3600, 200), "teal"), "PNG"), "media")
    with stored(path, upload_dir) as image:
        assert image.size == (1800, 100)


@pytest.mark.parametrize("content", [b"not an image or pdf", b"%PDF-1.4 broken"])
def test_media_rejects_bad_files(content: bytes) -> None:
    with pytest.raises(HTTPException) as error:
        upload(content, "media")
    assert error.value.status_code == 400


def test_image_kind_keeps_format_and_rejects_pdf(upload_dir: Path) -> None:
    assert upload(encoded(Image.new("RGB", (4, 4)), "JPEG"), "image").endswith(".jpg")
    with pytest.raises(HTTPException) as error:
        upload(pdf_bytes(), "image")
    assert error.value.status_code == 400


def test_resume_stays_a_pdf() -> None:
    assert upload(pdf_bytes(), "resume").endswith(".pdf")


def test_resume_must_be_a_readable_pdf() -> None:
    with pytest.raises(HTTPException) as error:
        upload(b"%PDF-1.4 this is not really a pdf", "resume")
    assert error.value.status_code == 400
