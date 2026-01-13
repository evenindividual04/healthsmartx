"""
Trust-Critical Backend API

A patient-centric healthcare backend focused on consent enforcement,
auditable access, and region-aware data routing.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api import access, auth, consents, eligibility, ledger
from app.api.v1 import v1_router
from app.core.config import settings
from app.core.logging import setup_logging
from app.core.middleware import RequestIDMiddleware
from app.core.rate_limit import RateLimitMiddleware
from app.db.models import Base
from app.db.session import engine, SessionLocal


# Setup structured logging on module load
setup_logging(json_format=settings.debug is False, level="INFO")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler - create tables on startup."""
    logger.info("Starting application", extra={"service": settings.app_name})
    # Create all tables
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created")
    yield
    logger.info("Shutting down application")


app = FastAPI(
    title=settings.app_name,
    description="""
## Trust-Critical Backend Slice

This API provides consent-driven, region-aware access to healthcare data
with an immutable audit ledger.

### Key Features

- **Consent Management**: Grant and revoke patient consent
- **Access Control**: Evaluate access based on active consent
- **Token Issuance**: Short-lived, scope-bound JWT tokens
- **Audit Ledger**: Append-only, hash-chained event log
- **Region Routing**: Deterministic patient-to-region mapping
- **ZKP Eligibility**: Privacy-preserving age verification
- **Authentication**: JWT-based auth with role-based access

### Security Guarantees

- No access without explicit patient consent
- All access attempts are logged to the ledger
- Tokens are time-limited and scope-restricted
- Ledger entries are immutable and verifiable
- Rate limiting prevents abuse (60 req/min)

### API Versioning

All endpoints are available at both root level and under `/v1/` prefix.
    """,
    version="0.1.0",
    lifespan=lifespan,
)

# Rate limiting middleware (must be added first to catch all requests)
app.add_middleware(RateLimitMiddleware, requests_per_minute=60, burst_size=10)

# Request ID middleware
app.add_middleware(RequestIDMiddleware)

# CORS middleware (configure appropriately for production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers at root level (backward compatibility)
app.include_router(auth.router)
app.include_router(consents.router)
app.include_router(access.router)
app.include_router(ledger.router)
app.include_router(eligibility.router)

# Include versioned router (v1)
app.include_router(v1_router)


@app.get("/", tags=["health"])
def root():
    """Health check endpoint."""
    return {"status": "healthy", "service": settings.app_name}


@app.get("/health", tags=["health"])
def health_check():
    """
    Detailed health check with database connectivity verification.
    
    Returns:
        - status: "healthy" or "degraded"
        - service: Application name
        - version: API version
        - database: "connected" or "error"
    """
    db_status = "connected"
    overall_status = "healthy"

    # Verify database connectivity
    try:
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        db.close()
    except Exception as e:
        logger.error("Database health check failed", extra={"error": str(e)})
        db_status = "error"
        overall_status = "degraded"

    return {
        "status": overall_status,
        "service": settings.app_name,
        "version": "0.1.0",
        "database": db_status,
    }
