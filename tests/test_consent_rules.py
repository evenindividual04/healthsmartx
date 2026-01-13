"""Tests for consent authorization rules."""

from datetime import timedelta

import pytest

from app.consent.rules import DenialReason, evaluate_consent
from app.core.time import utc_now
from app.db.models import Consent, Patient


class TestConsentRules:
    """Tests for consent evaluation logic."""

    def test_no_consent_exists(self, test_db):
        """Access denied when no consent exists."""
        # Create patient but no consent
        patient = Patient(patient_id="patient-1", home_region="ca-central-1")
        test_db.add(patient)
        test_db.commit()

        result = evaluate_consent(
            db=test_db,
            patient_id="patient-1",
            grantee_id="doctor-1",
            bundle_type="diabetes",
        )

        assert result.allowed is False
        assert result.denial_reason == DenialReason.NO_CONSENT

    def test_consent_expired(self, test_db):
        """Access denied when consent is expired."""
        # Create expired consent
        consent = Consent(
            patient_id="patient-1",
            grantee_id="doctor-1",
            scopes=["diabetes"],
            expires_at=utc_now() - timedelta(days=1),  # Expired yesterday
        )
        test_db.add(consent)
        test_db.commit()

        result = evaluate_consent(
            db=test_db,
            patient_id="patient-1",
            grantee_id="doctor-1",
            bundle_type="diabetes",
        )

        assert result.allowed is False
        assert result.denial_reason == DenialReason.CONSENT_EXPIRED

    def test_scope_mismatch(self, test_db):
        """Access denied when requested scope not in consent."""
        # Create consent with limited scope
        consent = Consent(
            patient_id="patient-1",
            grantee_id="doctor-1",
            scopes=["diabetes"],
            expires_at=utc_now() + timedelta(days=30),
        )
        test_db.add(consent)
        test_db.commit()

        result = evaluate_consent(
            db=test_db,
            patient_id="patient-1",
            grantee_id="doctor-1",
            bundle_type="prescriptions",  # Not in scope
        )

        assert result.allowed is False
        assert result.denial_reason == DenialReason.SCOPE_MISMATCH

    def test_consent_revoked(self, test_db):
        """Access denied when consent is revoked."""
        # Create revoked consent
        consent = Consent(
            patient_id="patient-1",
            grantee_id="doctor-1",
            scopes=["diabetes"],
            expires_at=utc_now() + timedelta(days=30),
            revoked=True,
        )
        test_db.add(consent)
        test_db.commit()

        result = evaluate_consent(
            db=test_db,
            patient_id="patient-1",
            grantee_id="doctor-1",
            bundle_type="diabetes",
        )

        assert result.allowed is False
        assert result.denial_reason == DenialReason.NO_CONSENT  # Revoked = not found

    def test_access_granted(self, test_db):
        """Access granted with valid consent."""
        # Create valid consent
        consent = Consent(
            patient_id="patient-1",
            grantee_id="doctor-1",
            scopes=["diabetes", "prescriptions"],
            expires_at=utc_now() + timedelta(days=30),
        )
        test_db.add(consent)
        test_db.commit()

        result = evaluate_consent(
            db=test_db,
            patient_id="patient-1",
            grantee_id="doctor-1",
            bundle_type="diabetes",
        )

        assert result.allowed is True
        assert result.consent is not None
        assert result.denial_reason is None
