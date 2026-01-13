"""API router with versioning support."""

from fastapi import APIRouter

from app.api import access, auth, consents, eligibility, ledger

# Version 1 API router
v1_router = APIRouter(prefix="/v1")

# Include all routes under /v1
v1_router.include_router(auth.router)
v1_router.include_router(consents.router)
v1_router.include_router(access.router)
v1_router.include_router(ledger.router)
v1_router.include_router(eligibility.router)
