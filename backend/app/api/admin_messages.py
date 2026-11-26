from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import require_admin, require_csrf
from app.core.db import get_db
from app.models import ContactMessage

router = APIRouter(prefix="/api/admin/messages")


@router.put("/{item_id}/read", dependencies=[Depends(require_csrf)])
def mark_read(item_id: int, _: int = Depends(require_admin), session: Session = Depends(get_db)) -> dict[str, str]:
    row = session.get(ContactMessage, item_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Message not found")
    row.is_read = True
    session.commit()
    return {"detail": "Message marked as read"}


@router.delete("/{item_id}", dependencies=[Depends(require_csrf)])
def delete_message(item_id: int, _: int = Depends(require_admin), session: Session = Depends(get_db)) -> dict[str, str]:
    row = session.get(ContactMessage, item_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Message not found")
    session.delete(row)
    session.commit()
    return {"detail": "Message deleted"}
