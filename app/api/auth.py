"""Authentication API endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, Field

from app.core.auth import (
    User,
    UserRole,
    authenticate_user,
    create_auth_token,
    get_current_user_required,
    register_user,
)

router = APIRouter(prefix="/auth", tags=["authentication"])


class Token(BaseModel):
    """Token response model."""

    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    """User response model."""

    user_id: str
    username: str
    role: str


class RegisterRequest(BaseModel):
    """User registration request."""

    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)
    role: UserRole = Field(default=UserRole.PATIENT)

    model_config = {
        "json_schema_extra": {
            "example": {
                "username": "newuser",
                "password": "securepass123",
                "role": "patient",
            }
        }
    }


@router.post(
    "/login",
    response_model=Token,
    summary="Login and get access token",
    description="""
    Authenticate with username and password to receive a JWT token.
    
    Use this token in the Authorization header for protected endpoints:
    `Authorization: Bearer <token>`
    
    **Demo users:**
    - patient1 / patient123 (patient role)
    - doctor1 / doctor123 (doctor role)
    - admin / admin123 (admin role)
    """,
)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
) -> Token:
    """Authenticate and return a JWT token."""
    user = authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_auth_token(user)
    return Token(access_token=token)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description="Create a new user account. Default role is patient.",
)
async def register(request: RegisterRequest) -> UserResponse:
    """Register a new user."""
    try:
        user = register_user(
            username=request.username,
            password=request.password,
            role=request.role,
        )
        return UserResponse(
            user_id=user.user_id,
            username=user.username,
            role=user.role.value,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user",
    description="Returns the currently authenticated user's information.",
)
async def get_me(
    user: Annotated[User, Depends(get_current_user_required)],
) -> UserResponse:
    """Get current authenticated user."""
    return UserResponse(
        user_id=user.user_id,
        username=user.username,
        role=user.role.value,
    )
