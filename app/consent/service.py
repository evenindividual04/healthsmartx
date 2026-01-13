"""Consent management service."""

from datetime import datetime

from sqlalchemy.orm import Session

from app.db.models import Consent
from app.ledger.writer import write_ledger_event


class ConsentNotFoundError(Exception):
    """Raised when a consent is not found."""

    pass


class ConsentService:
    """
    Service for managing patient consent records.

    All consent operations are logged to the audit ledger.
    """

    def __init__(self, db: Session):
        self.db = db

    def create_consent(
        self,
        patient_id: str,
        grantee_id: str,
        scopes: list[str],
        expires_at: datetime,
    ) -> Consent:
        """
        Create a new consent record.

        Logs a CONSENT_GRANTED event to the ledger.
        """
        consent = Consent(
            patient_id=patient_id,
            grantee_id=grantee_id,
            scopes=scopes,
            expires_at=expires_at,
        )

        self.db.add(consent)
        self.db.commit()
        self.db.refresh(consent)

        # Log to audit ledger
        write_ledger_event(
            self.db,
            event_type="CONSENT_GRANTED",
            payload={
                "consent_id": consent.consent_id,
                "patient_id": patient_id,
                "grantee_id": grantee_id,
                "scopes": scopes,
                "expires_at": expires_at.isoformat(),
            },
            actor_id=patient_id,  # Patient grants consent
        )

        return consent

    def revoke_consent(self, consent_id: str) -> Consent:
        """
        Revoke an existing consent.

        Logs a CONSENT_REVOKED event to the ledger.

        Raises:
            ConsentNotFoundError: If consent does not exist
        """
        consent = (
            self.db.query(Consent).filter(Consent.consent_id == consent_id).first()
        )

        if consent is None:
            raise ConsentNotFoundError(f"Consent {consent_id} not found")

        consent.revoked = True
        self.db.commit()
        self.db.refresh(consent)

        # Log to audit ledger
        write_ledger_event(
            self.db,
            event_type="CONSENT_REVOKED",
            payload={
                "consent_id": consent_id,
                "patient_id": consent.patient_id,
                "grantee_id": consent.grantee_id,
            },
            actor_id=consent.patient_id,
        )

        return consent

    def get_consent(self, consent_id: str) -> Consent | None:
        """Get a consent by ID."""
        return (
            self.db.query(Consent).filter(Consent.consent_id == consent_id).first()
        )

    def list_consents_for_patient(self, patient_id: str) -> list[Consent]:
        """List all consents for a patient."""
        return (
            self.db.query(Consent).filter(Consent.patient_id == patient_id).all()
        )
