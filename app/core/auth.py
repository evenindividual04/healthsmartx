"""User authentication and authorization."""

from datetime import timedelta
from enum import Enum
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from passlib.context import CryptContext
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.time import utc_now
from app.db.session import get_db


# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# OAuth2 scheme for token extraction
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)


class UserRole(str, Enum):
    """User roles for authorization."""

    PATIENT = "patient"
    DOCTOR = "doctor"
    ADMIN = "admin"


class TokenData(BaseModel):
    """Data encoded in JWT token."""

    user_id: str
    role: UserRole
    exp: int | None = None


class User(BaseModel):
    """User model for authentication."""

    user_id: str
    username: str
    role: UserRole
    disabled: bool = False


class UserInDB(User):
    """User with hashed password (for storage)."""

    hashed_password: str


# In-memory user store (replace with database in production)
# For demo purposes, we create some default users
_users_db: dict[str, UserInDB] = {}


def _init_demo_users():
    """Initialize demo users."""
    demo_users = [
        {
            "user_id": "patient-001",
            "username": "patient1",
            "password": "patient123",
            "role": UserRole.PATIENT,
        },
        {
            "user_id": "doctor-001",
            "username": "doctor1",
            "password": "doctor123",
            "role": UserRole.DOCTOR,
        },
        {
            "user_id": "admin-001",
            "username": "admin",
            "password": "admin123",
            "role": UserRole.ADMIN,
        },
    ]
    for user in demo_users:
        _users_db[user["username"]] = UserInDB(
            user_id=user["user_id"],
            username=user["username"],
            hashed_password=pwd_context.hash(user["password"]),
            role=user["role"],
        )


# Initialize demo users on module load
_init_demo_users()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)


def hash_password(password: str) -> str:
    """Hash a password."""
    return pwd_context.hash(password)


def get_user(username: str) -> UserInDB | None:
    """Get user by username."""
    return _users_db.get(username)


def authenticate_user(username: str, password: str) -> UserInDB | None:
    """Authenticate user with username and password."""
    user = get_user(username)
    if not user:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user


def create_auth_token(user: User, expires_minutes: int | None = None) -> str:
    """Create a JWT authentication token."""
    expire_delta = timedelta(minutes=expires_minutes or 60)  # 1 hour default
    expire = utc_now() + expire_delta

    payload = {
        "sub": user.user_id,
        "username": user.username,
        "role": user.role.value,
        "exp": expire,
        "iat": utc_now(),
        "type": "auth",  # Distinguish from access tokens
    }

    return jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def decode_auth_token(token: str) -> TokenData | None:
    """Decode and validate an auth token."""
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        return TokenData(
            user_id=payload.get("sub"),
            role=UserRole(payload.get("role")),
        )
    except (jwt.InvalidTokenError, ValueError):
        return None


async def get_current_user(
    token: Annotated[str | None, Depends(oauth2_scheme)],
) -> User | None:
    """
    Get current user from token.

    Returns None if no token or invalid token (allows optional auth).
    """
    if not token:
        return None

    token_data = decode_auth_token(token)
    if not token_data:
        return None

    # Find user by ID
    for user in _users_db.values():
        if user.user_id == token_data.user_id:
            return User(
                user_id=user.user_id,
                username=user.username,
                role=user.role,
                disabled=user.disabled,
            )

    return None


async def get_current_user_required(
    user: Annotated[User | None, Depends(get_current_user)],
) -> User:
    """
    Get current user, raising 401 if not authenticated.

    Use this for protected endpoints.
    """
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


async def get_current_patient(
    user: Annotated[User, Depends(get_current_user_required)],
) -> User:
    """Get current user, ensuring they are a patient."""
    if user.role != UserRole.PATIENT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Patient access required",
        )
    return user


async def get_current_doctor(
    user: Annotated[User, Depends(get_current_user_required)],
) -> User:
    """Get current user, ensuring they are a doctor."""
    if user.role != UserRole.DOCTOR:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Doctor access required",
        )
    return user


async def get_current_admin(
    user: Annotated[User, Depends(get_current_user_required)],
) -> User:
    """Get current user, ensuring they are an admin."""
    if user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return user


def register_user(username: str, password: str, role: UserRole) -> User:
    """Register a new user."""
    if username in _users_db:
        raise ValueError("Username already exists")

    user_id = f"{role.value}-{len(_users_db) + 1:03d}"
    user = UserInDB(
        user_id=user_id,
        username=username,
        hashed_password=hash_password(password),
        role=role,
    )
    _users_db[username] = user

    return User(
        user_id=user.user_id,
        username=user.username,
        role=user.role,
    )
