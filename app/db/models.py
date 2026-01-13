"""SQLAlchemy models for the trust-critical backend."""

import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, String, Text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.core.time import utc_now


class Base(DeclarativeBase):
    """Base class for all models."""

    pass


class Patient(Base):
    """
    Minimal patient metadata for region-aware routing.

    Notes:
    - patient_id is pseudonymous (not a real-world identifier)
    - No personal or clinical data is stored here
    - home_region drives storage locality and access token scoping
    """

    __tablename__ = "patients"

    patient_id: Mapped[str] = mapped_column(String(255), primary_key=True)
    home_region: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )


class Consent(Base):
    """
    Patient-granted consent records.

    Notes:
    - A consent is valid only if: revoked = false AND expires_at > now()
    - Scope enforcement is evaluated at access time
    - Historical consent state is preserved for audit
    """

    __tablename__ = "consents"

    consent_id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    patient_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    grantee_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    # Store scopes as JSON array for SQLite compatibility
    # (PostgreSQL would use ARRAY(String))
    scopes: Mapped[list] = mapped_column(JSON, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    revoked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )


class LedgerEvent(Base):
    """
    Append-only, hash-chained audit events.

    ╔══════════════════════════════════════════════════════════════════╗
    ║  SECURITY INVARIANT: THIS TABLE IS APPEND-ONLY                   ║
    ║  ─────────────────────────────────────────────────────────────   ║
    ║  • Rows are NEVER updated                                        ║
    ║  • Rows are NEVER deleted                                        ║
    ║  • Only INSERT operations are permitted                          ║
    ║                                                                  ║
    ║  Any violation breaks the hash chain and will be detected by     ║
    ║  the ledger verification process.                                ║
    ║                                                                  ║
    ║  In production (PostgreSQL), enforce with database triggers.     ║
    ╚══════════════════════════════════════════════════════════════════╝

    Fields:
    - previous_hash: Links to the prior ledger entry (null for genesis)
    - block_hash: Provides tamper evidence via hash chaining
    - payload: Event-specific data (consent_id, bundle_type, etc.)
    """

    __tablename__ = "ledger_events"

    event_id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        index=True,
    )
    event_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    actor_id: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    payload_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    previous_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    block_hash: Mapped[str] = mapped_column(String(64), nullable=False)


class EligibilityProof(Base):
    """
    Eligibility verification metadata.

    ╔══════════════════════════════════════════════════════════════════╗
    ║  PRIVACY INVARIANT: STORE METADATA ONLY                          ║
    ║  ─────────────────────────────────────────────────────────────   ║
    ║  • NEVER store proof bytes                                       ║
    ║  • NEVER store commitments                                       ║
    ║  • NEVER store anything replayable                               ║
    ║  • NEVER store patient-identifying data                          ║
    ║                                                                  ║
    ║  Proofs are ephemeral. Only verification RESULTS are persisted. ║
    ╚══════════════════════════════════════════════════════════════════╝
    """

    __tablename__ = "eligibility_proofs"

    proof_id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    proof_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
    )  # e.g., "age"
    verifier_id: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
    )
    result: Mapped[bool] = mapped_column(Boolean, nullable=False)  # pass/fail
    threshold: Mapped[int] = mapped_column(nullable=False)  # e.g., 18
    challenge_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )  # Hash of the challenge, not the challenge itself
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        index=True,
    )
    ledger_event_id: Mapped[str | None] = mapped_column(
        String(36),
        nullable=True,
    )  # Reference to audit ledger

