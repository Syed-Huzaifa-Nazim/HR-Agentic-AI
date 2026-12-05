from __future__ import annotations

import uuid
from typing import List, Optional

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.models.core import CompanyMember
from app.models.ledger import Notification
from app.utils.time import utcnow


def notify_company_roles(
    db: Session,
    *,
    company_id: uuid.UUID,
    roles: Optional[List[str]],
    notif_type: str,
    title: str,
    body: str,
    link: Optional[str] = None,
) -> None:
    stmt = select(CompanyMember.user_id).where(
        CompanyMember.company_id == company_id,
        CompanyMember.status == "active",
    )
    if roles:
        stmt = stmt.where(CompanyMember.role.in_(roles))
    user_ids = db.scalars(stmt).all()
    for uid in user_ids:
        db.add(
            Notification(
                company_id=company_id,
                user_id=uid,
                type=notif_type,
                title=title,
                body=body,
                link=link,
            )
        )


def list_notifications(db: Session, *, company_id: uuid.UUID, user_id: uuid.UUID, limit: int = 30) -> dict:
    rows = db.scalars(
        select(Notification)
        .where(Notification.company_id == company_id, Notification.user_id == user_id)
        .order_by(Notification.created_at.desc())
        .limit(limit)
    ).all()
    unread = sum(1 for r in rows if r.read_at is None)
    return {
        "unread_count": unread,
        "items": [
            {
                "id": str(r.id),
                "type": r.type,
                "title": r.title,
                "body": r.body,
                "link": r.link,
                "read_at": r.read_at.isoformat() if r.read_at else None,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ],
    }


def mark_notification_read(db: Session, *, notification_id: uuid.UUID, user_id: uuid.UUID) -> None:
    notif = db.scalar(
        select(Notification).where(Notification.id == notification_id, Notification.user_id == user_id)
    )
    if not notif:
        raise NotFoundError("Notification not found")
    if notif.read_at is None:
        notif.read_at = utcnow()
        db.commit()


def mark_all_read(db: Session, *, company_id: uuid.UUID, user_id: uuid.UUID) -> None:
    db.execute(
        update(Notification)
        .where(
            Notification.company_id == company_id,
            Notification.user_id == user_id,
            Notification.read_at.is_(None),
        )
        .values(read_at=utcnow())
    )
    db.commit()
