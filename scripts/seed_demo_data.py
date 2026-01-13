#!/usr/bin/env python3
"""
Demo Data Seeding Script

Populates the database with sample data for testing and demonstrations.

Usage:
    python scripts/seed_demo_data.py

This creates:
- Sample patients in different regions
- Sample consents with various scopes
- Sample ledger events
"""

import sys
from datetime import timedelta
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.time import utc_now
from app.db.models import Base, Consent, Patient
from app.ledger.writer import write_ledger_event


def main():
    """Seed the database with demo data."""
    print("🌱 Seeding demo data...")
    print()

    # Connect to database
    engine = create_engine(
        settings.database_url,
        connect_args=(
            {"check_same_thread": False}
            if settings.database_url.startswith("sqlite")
            else {}
        ),
    )
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()

    # Create patients
    patients = [
        Patient(patient_id="ON-12345", home_region="ca-central-1"),
        Patient(patient_id="BC-67890", home_region="ca-west-1"),
        Patient(patient_id="QC-11111", home_region="ca-east-1"),
        Patient(patient_id="AB-22222", home_region="ca-west-1"),
    ]

    for patient in patients:
        existing = db.query(Patient).filter(Patient.patient_id == patient.patient_id).first()
        if not existing:
            db.add(patient)
            print(f"   ✅ Created patient: {patient.patient_id} ({patient.home_region})")
        else:
            print(f"   ⏭️  Patient exists: {patient.patient_id}")

    db.commit()

    # Create consents
    consents_data = [
        {
            "patient_id": "ON-12345",
            "grantee_id": "doctor-789",
            "scopes": ["diabetes", "prescriptions"],
            "expires_at": utc_now() + timedelta(days=30),
        },
        {
            "patient_id": "BC-67890",
            "grantee_id": "clinic-456",
            "scopes": ["cardiology", "imaging"],
            "expires_at": utc_now() + timedelta(days=60),
        },
        {
            "patient_id": "QC-11111",
            "grantee_id": "doctor-789",
            "scopes": ["general"],
            "expires_at": utc_now() + timedelta(days=7),
        },
    ]

    print()
    for consent_data in consents_data:
        # Check if consent already exists
        existing = (
            db.query(Consent)
            .filter(
                Consent.patient_id == consent_data["patient_id"],
                Consent.grantee_id == consent_data["grantee_id"],
                Consent.revoked == False,
            )
            .first()
        )
        if not existing:
            consent = Consent(**consent_data)
            db.add(consent)
            db.commit()
            
            # Log to ledger
            write_ledger_event(
                db,
                event_type="CONSENT_GRANTED",
                payload={
                    "consent_id": consent.consent_id,
                    "patient_id": consent.patient_id,
                    "grantee_id": consent.grantee_id,
                    "scopes": consent.scopes,
                },
                actor_id=consent.patient_id,
            )
            print(f"   ✅ Created consent: {consent.patient_id} → {consent.grantee_id}")
        else:
            print(f"   ⏭️  Consent exists: {consent_data['patient_id']} → {consent_data['grantee_id']}")

    db.close()

    print()
    print("✅ Demo data seeding complete!")
    print()
    print("Try these commands:")
    print("   curl -X POST http://localhost:8000/access/check \\")
    print('        -H "Content-Type: application/json" \\')
    print('        -d \'{"doctor_id": "doctor-789", "patient_id": "ON-12345", "bundle_type": "diabetes"}\'')


if __name__ == "__main__":
    main()
