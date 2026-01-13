"""Consent authorization rules and evaluation logic."""

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum

from sqlalchemy.orm import Session

from app.core.time import utc_now
from app.db.models import Consent


def _ensure_tz_aware(dt: datetime) -> datetime:
    """Ensure datetime is timezone-aware (SQLite returns naive datetimes)."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


class DenialReason(str, Enum):
    """Reasons for access denial."""

    NO_CONSENT = "No active consent exists"
    CONSENT_EXPIRED = "Consent has expired"
    SCOPE_MISMATCH = "Requested scope not permitted"
    CONSENT_REVOKED = "Consent has been revoked"


@dataclass
class AuthorizationResult:
    """Result of an authorization check."""

    allowed: bool
    consent: Consent | None = None
    denial_reason: DenialReason | None = None


def find_active_consent(
    db: Session,
    patient_id: str,
    grantee_id: str,
) -> Consent | None:
    """
    Find an active (non-revoked, non-expired) consent.

    Returns the first matching consent or None.
    """
    return (
        db.query(Consent)
        .filter(
            Consent.patient_id == patient_id,
            Consent.grantee_id == grantee_id,
            Consent.revoked == False,  # noqa: E712
        )
        .first()
    )


def evaluate_consent(
    db: Session,
    patient_id: str,
    grantee_id: str,
    bundle_type: str,
) -> AuthorizationResult:
    """
    Evaluate whether access is authorized based on consent.

    Authorization proceeds in strict order:
    1. Consent existence check
    2. Revocation check
    3. Expiry validation
    4. Scope validation

    Returns AuthorizationResult with allowed status and reason if denied.
    """
    # Step 1: Find consent
    consent = find_active_consent(db, patient_id, grantee_id)

    if consent is None:
        return AuthorizationResult(
            allowed=False,
            denial_reason=DenialReason.NO_CONSENT,
        )

    # Step 2: Check revocation (already filtered, but explicit check)
    if consent.revoked:
        return AuthorizationResult(
            allowed=False,
            consent=consent,
            denial_reason=DenialReason.CONSENT_REVOKED,
        )

    # Step 3: Check expiry
    expires_at = _ensure_tz_aware(consent.expires_at)
    if expires_at <= utc_now():
        return AuthorizationResult(
            allowed=False,
            consent=consent,
            denial_reason=DenialReason.CONSENT_EXPIRED,
        )

    # Step 4: Check scope
    if bundle_type not in consent.scopes:
        return AuthorizationResult(
            allowed=False,
            consent=consent,
            denial_reason=DenialReason.SCOPE_MISMATCH,
        )

    # All checks passed
    return AuthorizationResult(
        allowed=True,
        consent=consent,
    )
