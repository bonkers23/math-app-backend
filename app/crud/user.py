"""
Database access functions for the User model.
Kept free of HTTP/FastAPI concerns so it's independently testable.
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models.user import User
from app.schemas.user import UserCreate


def get_user_by_id(db: Session, user_id: uuid.UUID | str) -> User | None:
    return db.execute(select(User).where(User.id == user_id)).scalar_one_or_none()


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.execute(
        select(User).where(User.email == email.lower())
    ).scalar_one_or_none()


def get_user_by_username(db: Session, username: str) -> User | None:
    return db.execute(
        select(User).where(User.username == username)
    ).scalar_one_or_none()


def get_user_by_identifier(db: Session, identifier: str) -> User | None:
    """Look up a user by username OR email — used at login."""
    return db.execute(
        select(User).where(
            or_(User.username == identifier, User.email == identifier.lower())
        )
    ).scalar_one_or_none()


def create_user(db: Session, user_in: UserCreate) -> User:
    db_user = User(
        username=user_in.username,
        email=user_in.email.lower(),
        hashed_password=hash_password(user_in.password),
        full_name=user_in.full_name,
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def authenticate_user(db: Session, identifier: str, password: str) -> User | None:
    """
    Returns the User if credentials are valid, else None.
    Does NOT check lockout state — that's handled by the caller so it can
    return the right HTTP error (locked vs. invalid credentials).
    """
    user = get_user_by_identifier(db, identifier)
    if user is None:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user


def register_failed_login(db: Session, user: User, max_attempts: int, lockout_minutes: int) -> None:
    from datetime import timedelta

    user.failed_login_attempts += 1
    if user.failed_login_attempts >= max_attempts:
        user.locked_until = datetime.now(timezone.utc) + timedelta(minutes=lockout_minutes)
    db.add(user)
    db.commit()


def reset_failed_login(db: Session, user: User) -> None:
    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = datetime.now(timezone.utc)
    db.add(user)
    db.commit()


def is_locked(user: User) -> bool:
    if user.locked_until is None:
        return False
    locked_until = user.locked_until
    if locked_until.tzinfo is None:
        locked_until = locked_until.replace(tzinfo=timezone.utc)
    return locked_until > datetime.now(timezone.utc)
