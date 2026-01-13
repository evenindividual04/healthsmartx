"""Tests for region resolution."""

import pytest

from app.db.models import Patient
from app.routing.region_resolver import (
    PatientNotFoundError,
    resolve_patient_region,
)


class TestRegionResolution:
    """Tests for patient-to-region resolution."""

    def test_resolve_known_region(self, test_db):
        """Region resolves to correct vault."""
        patient = Patient(patient_id="ON-12345", home_region="ca-central-1")
        test_db.add(patient)
        test_db.commit()

        result = resolve_patient_region(test_db, "ON-12345")

        assert result.region == "ca-central-1"
        assert result.vault == "ontario-health-vault"

    def test_resolve_bc_region(self, test_db):
        """BC region resolves correctly."""
        patient = Patient(patient_id="BC-67890", home_region="ca-west-1")
        test_db.add(patient)
        test_db.commit()

        result = resolve_patient_region(test_db, "BC-67890")

        assert result.region == "ca-west-1"
        assert result.vault == "bc-health-vault"

    def test_resolve_unknown_region(self, test_db):
        """Unknown region falls back to default vault."""
        patient = Patient(patient_id="XX-99999", home_region="unknown-region")
        test_db.add(patient)
        test_db.commit()

        result = resolve_patient_region(test_db, "XX-99999")

        assert result.region == "unknown-region"
        assert result.vault == "default-vault"

    def test_patient_not_found(self, test_db):
        """Error raised when patient does not exist."""
        with pytest.raises(PatientNotFoundError):
            resolve_patient_region(test_db, "nonexistent")
