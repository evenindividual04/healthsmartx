"""Tests for end-to-end access flow."""

from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.models import Base, Consent, Patient
from app.db.session import get_db
from app.core.time import utc_now
from app.main import app


# Test database setup
engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def setup_database():
    """Create and drop tables for each test."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    """Test client fixture."""
    return TestClient(app)


@pytest.fixture
def seed_data():
    """Seed test data."""
    db = TestingSessionLocal()
    
    # Create patient
    patient = Patient(patient_id="ON-12345", home_region="ca-central-1")
    db.add(patient)
    
    # Create valid consent
    consent = Consent(
        patient_id="ON-12345",
        grantee_id="doctor-789",
        scopes=["diabetes", "prescriptions"],
        expires_at=utc_now() + timedelta(days=30),
    )
    db.add(consent)
    db.commit()
    db.close()


class TestAccessFlow:
    """End-to-end access flow tests."""

    def test_access_granted_with_valid_consent(self, client, seed_data):
        """Access is granted when consent is valid."""
        response = client.post(
            "/access/check",
            json={
                "doctor_id": "doctor-789",
                "patient_id": "ON-12345",
                "bundle_type": "diabetes",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["allowed"] is True
        assert "access_token" in data
        assert data["region"] == "ca-central-1"

    def test_access_denied_no_consent(self, client):
        """Access denied when no consent exists."""
        # Create patient without consent
        db = TestingSessionLocal()
        patient = Patient(patient_id="QC-99999", home_region="ca-east-1")
        db.add(patient)
        db.commit()
        db.close()

        response = client.post(
            "/access/check",
            json={
                "doctor_id": "doctor-123",
                "patient_id": "QC-99999",
                "bundle_type": "diabetes",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["allowed"] is False
        assert "No active consent" in data["reason"]

    def test_access_denied_scope_mismatch(self, client, seed_data):
        """Access denied when scope doesn't match."""
        response = client.post(
            "/access/check",
            json={
                "doctor_id": "doctor-789",
                "patient_id": "ON-12345",
                "bundle_type": "cardiology",  # Not in consent scope
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["allowed"] is False
        assert "scope" in data["reason"].lower()

    def test_ledger_records_access(self, client, seed_data):
        """Access attempts are recorded in ledger."""
        # Make an access check
        client.post(
            "/access/check",
            json={
                "doctor_id": "doctor-789",
                "patient_id": "ON-12345",
                "bundle_type": "diabetes",
            },
        )

        # Check ledger
        response = client.get("/ledger/events")
        assert response.status_code == 200
        
        events = response.json()
        assert len(events) > 0
        assert any(e["event_type"] == "ACCESS_GRANTED" for e in events)


class TestConsentAPI:
    """Consent management API tests."""

    def test_create_consent(self, client):
        """Create a new consent."""
        response = client.post(
            "/consents",
            json={
                "patient_id": "ON-12345",
                "grantee_id": "doctor-789",
                "scopes": ["diabetes"],
                "expires_at": "2026-12-31T23:59:59Z",
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["status"] == "granted"
        assert "consent_id" in data

    def test_revoke_consent(self, client, seed_data):
        """Revoke an existing consent."""
        # First create a consent
        create_response = client.post(
            "/consents",
            json={
                "patient_id": "ON-12345",
                "grantee_id": "doctor-999",
                "scopes": ["cardiology"],
                "expires_at": "2026-12-31T23:59:59Z",
            },
        )
        consent_id = create_response.json()["consent_id"]

        # Revoke it
        response = client.post(f"/consents/{consent_id}/revoke")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "revoked"
