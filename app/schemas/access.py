"""Pydantic schemas for access check operations."""

from pydantic import BaseModel, Field


class AccessCheckRequest(BaseModel):
    """Request body for checking access."""

    doctor_id: str = Field(..., description="Requesting doctor/clinic identifier")
    patient_id: str = Field(..., description="Patient whose data is being accessed")
    bundle_type: str = Field(..., description="Type of data bundle requested")

    model_config = {
        "json_schema_extra": {
            "example": {
                "doctor_id": "doctor-789",
                "patient_id": "ON-12345",
                "bundle_type": "diabetes",
            }
        }
    }


class AccessGrantedResponse(BaseModel):
    """Response when access is granted."""

    allowed: bool = True
    access_token: str = Field(..., description="Short-lived JWT access token")
    region: str = Field(..., description="Data storage region")

    model_config = {
        "json_schema_extra": {
            "example": {
                "allowed": True,
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "region": "ca-central-1",
            }
        }
    }


class AccessDeniedResponse(BaseModel):
    """Response when access is denied."""

    allowed: bool = False
    reason: str = Field(..., description="Reason for denial")

    model_config = {
        "json_schema_extra": {
            "example": {
                "allowed": False,
                "reason": "Scope Mismatch",
            }
        }
    }
