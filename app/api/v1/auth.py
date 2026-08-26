"""
Authentication endpoints: register, login, refresh, logout, current-user.
"""
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from jose import JWTError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_active_user
from app.core.config import settings
from app.core.database import get_db
from app.core.limiter import limiter
from app.core.security import (
    TokenType,
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
)
from app.crud.refresh_token import (
    get_valid_refresh_token,
    revoke_all_user_tokens,
    revoke_refresh_token,
    store_refresh_token,
)
from app.crud.user import (
    create_user,
    get_user_by_email,
    get_user_by_id,
    get_user_by_identifier,
    get_user_by_username,
    is_locked,
    register_failed_login,
    reset_failed_login,
)
from app.models.user import User
from app.schemas.common import Message
from app.schemas.token import RefreshRequest, Token
from app.schemas.user import UserCreate, UserLogin, UserResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _issue_token_pair(db: Session, user: User, request: Request) -> Token:
    access_token = create_access_token(str(user.id))
    refresh_token = create_refresh_token(str(user.id))

    store_refresh_token(
        db,
        user_id=user.id,
        raw_token=refresh_token,
        expires_delta=timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )

    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new account",
)
@limiter.limit(settings.RATE_LIMIT_REGISTER)
def register(request: Request, user_in: UserCreate, db: Session = Depends(get_db)):
    if get_user_by_username(db, user_in.username):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username is already taken",
        )
    if get_user_by_email(db, user_in.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    try:
        user = create_user(db, user_in)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email already exists",
        )

    return user


@router.post("/login", response_model=Token, summary="Log in and receive a token pair")
@limiter.limit(settings.RATE_LIMIT_LOGIN)
def login(request: Request, credentials: UserLogin, db: Session = Depends(get_db)):
    # Generic 401 message is used for every "invalid" case below so we never
    # leak whether a given username/email is registered.
    invalid_credentials = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Incorrect username/email or password",
    )

    user = get_user_by_identifier(db, credentials.identifier)
    if user is None:
        raise invalid_credentials

    if is_locked(user):
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail=(
                "Account temporarily locked due to too many failed login attempts. "
                "Please try again later."
            ),
        )

    if not verify_password(credentials.password, user.hashed_password):
        register_failed_login(
            db, user, settings.MAX_FAILED_LOGIN_ATTEMPTS, settings.ACCOUNT_LOCKOUT_MINUTES
        )
        raise invalid_credentials

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated",
        )

    reset_failed_login(db, user)
    return _issue_token_pair(db, user, request)


@router.post("/refresh", response_model=Token, summary="Exchange a refresh token for a new pair")
def refresh(request: Request, body: RefreshRequest, db: Session = Depends(get_db)):
    try:
        payload = decode_token(body.refresh_token)
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    if payload.get("type") != TokenType.REFRESH.value:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type; expected a refresh token",
        )

    stored = get_valid_refresh_token(db, body.refresh_token)
    if stored is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has been revoked or has expired",
        )

    user = get_user_by_id(db, payload.get("sub"))
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User no longer exists or is inactive",
        )

    # Rotate: revoke the used refresh token, issue a brand new pair.
    revoke_refresh_token(db, stored)
    return _issue_token_pair(db, user, request)


@router.post("/logout", response_model=Message, summary="Revoke a refresh token")
def logout(body: RefreshRequest, db: Session = Depends(get_db)):
    stored = get_valid_refresh_token(db, body.refresh_token)
    if stored is not None:
        revoke_refresh_token(db, stored)
    # Always return 200 even if the token was already invalid/expired —
    # the end state the client wants (logged out) is achieved either way.
    return Message(detail="Successfully logged out")


@router.post(
    "/logout-all",
    response_model=Message,
    summary="Revoke every refresh token for the current user (all devices)",
)
def logout_all(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    revoke_all_user_tokens(db, current_user.id)
    return Message(detail="Logged out from all devices")


@router.get("/me", response_model=UserResponse, summary="Get the current authenticated user")
def read_current_user(current_user: User = Depends(get_current_active_user)):
    return current_user




# HTTPs

# SSL

# TSL --> SSL


# HTTP Methods, Requests, Responses, Status, codes, and server errors....


# Client (Your user phone)
#          |
#          |Http Request
#          |
# Sever/Backend API
#        |
#        |HTTP Response
# Client



# GET / users
# FastAPI Server Returns JSON 
# Back to User mobile phone


# GET / users

# POST / login


# HTTP Method (GET, POST, PUT, PATCH, DELETE)

# GET /users


# GET with FastAPI

# from fastapi import FastAPI
# app = FastAPI()
# @app.get("/users")
# def get_users(user_id: int):
#     return {
#         "Message": user_id
#     }


# GET /users/200



# POST Method.......

# POST /users
# Content-Type: application/json

# Body:
# {
#     "name": "Bob",
#     "age": 18
# }


# from fastapi import FastAPI
# app = FastAPI()

# @app.post("/users")
# def create_user():
#     return {
#         "message": "User created"
#     }




# PUT

# Existing user.....

# {
#     "name": "Bob",
#     "age": 14,
#     "city": "Delhi"
# }

# # PUT /users/1
# {
#     "name": "Bob",
#        "age": 27,
#        "city": "Bombay" 
# }

# FastAPI PUT

# from fastapi import FastAPI
# app = FastAPI()
# @app.put("/users/{user_id}")
# def update_user(user_id: int):
#     return{
#         "message": "User updated",
#         "user_id": user_id
#     }


# PATCH Method.........

# {
#     "name": "Bob",
#     "age": 14,
#     "city": "Delhi"
# }

# PATCH /users/1
# Body:
# {
#     "age": 26
# }

# PUt vs PATCH




# DELETE Method.......

# DELETE /users/10



# CRUD OPERATION....

# Create --> POST
# Update  --> PUT/ PATCH
# Read --> GET
# Delete --> DELETE


# HTTP Response.......

# HTTP reposnes cotains.....
# Status Code
# Headers
# Body



# Status Codes.........


# 1xx --> Information

# 100 continue




# 2xx --> Success

# 200 OK
# GET /users 

# 201 Created

# 202 Accepeted

# 204 No content
# DELETE



# POST /users

# 3xx --> Redirect

# 301 Moved Permently
# 302 Found
# 307 Temperory Redirect
# 308 Permenent Redirect


# http://example.com

# we may redirect to:
# https://example.com



# 4xx --> Client Errors

# 400 Bad request

# {
#     "age": "hello"
# }

# {
#     "age": 23
# }

# 401 Unauthrozied.......

# GET /profile

# 401 UUnauthrozied

# 403 Forbdden

# 404 Not found

# GET /users/999999

# GET /wrong-url

# 5xx --> Server Error

# 500 Internal Server Error

# @app.get("/divide")
# def divide():
#     number = 10 / 0
#     return number


# 501 Not Implemented

# 502 Bad Gateway
# postgre --> fastapi


# 503 service unavailable

# 504 gateway timeout 

# API 