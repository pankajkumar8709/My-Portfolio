from fastapi import APIRouter, Depends, File, Form, UploadFile

from app.api.deps import require_admin, require_csrf
from app.schemas.common import UploadOut
from app.services.uploads import save_upload

router = APIRouter(prefix="/api/admin/upload")


@router.post("", response_model=UploadOut, dependencies=[Depends(require_csrf)])
async def upload(kind: str = Form(...), file: UploadFile = File(...), _: int = Depends(require_admin)) -> UploadOut:
    return UploadOut(path=await save_upload(file, kind))
