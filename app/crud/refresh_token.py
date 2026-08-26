"""
Database access functions for RefreshToken (session) management.
"""
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_refresh_token
from app.models.refresh_token import RefreshToken


def store_refresh_token(
    db: Session,
    user_id: uuid.UUID,
    raw_token: str,
    expires_delta: timedelta,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> RefreshToken:
    record = RefreshToken(
        user_id=user_id,
        token_hash=hash_refresh_token(raw_token),
        expires_at=datetime.now(timezone.utc) + expires_delta,
        created_at=datetime.now(timezone.utc),
        user_agent=user_agent,
        ip_address=ip_address,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def get_valid_refresh_token(db: Session, raw_token: str) -> RefreshToken | None:
    token_hash = hash_refresh_token(raw_token)
    record = db.execute(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    ).scalar_one_or_none()

    if record is None or record.revoked:
        return None

    expires_at = record.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        return None

    return record


def revoke_refresh_token(db: Session, record: RefreshToken) -> None:
    record.revoked = True
    db.add(record)
    db.commit()


def revoke_all_user_tokens(db: Session, user_id: uuid.UUID) -> None:
    db.query(RefreshToken).filter(
        RefreshToken.user_id == user_id, RefreshToken.revoked.is_(False)
    ).update({"revoked": True})
    db.commit()
