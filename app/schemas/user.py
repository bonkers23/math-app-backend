"""
Pydantic schemas for user registration, login, and responses.
"""
import re
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

USERNAME_REGEX = re.compile(r"^[a-zA-Z0-9_]+$")


class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=30, examples=["math_wizard"])
    email: EmailStr = Field(..., examples=["student@example.com"])


class UserCreate(UserBase):
    password: str = Field(..., min_length=8, max_length=128, examples=["StrongPass123!"])
    full_name: str | None = Field(None, max_length=120)

    @field_validator("username")
    @classmethod
    def username_valid_chars(cls, v: str) -> str:
        if not USERNAME_REGEX.match(v):
            raise ValueError("Username may only contain letters, numbers, and underscores")
        return v

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not re.search(r"[A-Z]", v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not re.search(r"[a-z]", v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not re.search(r"\d", v):
            raise ValueError("Password must contain at least one digit")
        return v


class UserLogin(BaseModel):
    """Login accepts either a username or an email in `identifier`."""

    identifier: str = Field(..., description="Username or email", examples=["math_wizard"])
    password: str = Field(..., min_length=1, examples=["StrongPass123!"])


class UserResponse(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    full_name: str | None = None
    is_active: bool
    is_verified: bool
    total_xp: int
    level: int
    current_streak: int
    created_at: datetime
    last_login_at: datetime | None = None


class UserUpdate(BaseModel):
    full_name: str | None = Field(None, max_length=120)
    email: EmailStr | None = None
