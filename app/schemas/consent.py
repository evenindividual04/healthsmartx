"""Pydantic schemas for consent operations."""

from datetime import datetime

from pydantic import BaseModel, Field


class ConsentCreate(BaseModel):
    """Request body for creating a consent."""

    patient_id: str = Field(..., description="Patient identifier")
    grantee_id: str = Field(..., description="Doctor or clinic identifier")
    scopes: list[str] = Field(
        ..., description="Permitted bundle types (e.g., ['diabetes', 'prescriptions'])"
    )
    expires_at: datetime = Field(..., description="Consent expiry timestamp")

    model_config = {
        "json_schema_extra": {
            "example": {
                "patient_id": "ON-12345",
                "grantee_id": "doctor-789",
                "scopes": ["diabetes", "prescriptions"],
                "expires_at": "2026-02-01T00:00:00Z",
            }
        }
    }


class ConsentResponse(BaseModel):
    """Response after consent creation or revocation."""

    consent_id: str
    status: str

    model_config = {
        "json_schema_extra": {
            "example": {
                "consent_id": "550e8400-e29b-41d4-a716-446655440000",
                "status": "granted",
            }
        }
    }


class ConsentDetail(BaseModel):
    """Detailed consent information."""

    consent_id: str
    patient_id: str
    grantee_id: str
    scopes: list[str]
    expires_at: datetime
    revoked: bool
    created_at: datetime

    model_config = {"from_attributes": True}
