"""Pydantic schemas for eligibility verification."""

from pydantic import BaseModel, Field


class ChallengeRequest(BaseModel):
    """Request to issue a verification challenge."""
    
    verifier_id: str = Field(..., description="ID of the verifying entity")
    threshold: int = Field(18, description="Age threshold to verify (default: 18)")

    model_config = {
        "json_schema_extra": {
            "example": {
                "verifier_id": "clinic-456",
                "threshold": 18,
            }
        }
    }


class ChallengeResponse(BaseModel):
    """Response containing the challenge nonce."""
    
    nonce: str = Field(..., description="Single-use challenge nonce")
    threshold: int = Field(..., description="Age threshold for this challenge")
    expires_in_seconds: int = Field(..., description="Nonce expiry time")

    model_config = {
        "json_schema_extra": {
            "example": {
                "nonce": "a1b2c3d4e5f6...",
                "threshold": 18,
                "expires_in_seconds": 300,
            }
        }
    }


class AgeProofSubmission(BaseModel):
    """
    Proof submission from patient/wallet.
    
    Note: This contains the proof data but NOT the witness (DOB).
    The witness never leaves the patient's device.
    
    BigInt fields accept both int and str since JavaScript's BigInt
    serializes to string in JSON.
    """
    
    nonce: str = Field(..., description="Challenge nonce this proof is bound to")
    commitment_value_hash: str = Field(..., description="H(DOB || blinding)")
    commitment_public: int | str = Field(..., description="g^blinding mod p")
    challenge_response: int | str = Field(..., description="Schnorr response s")
    public_nonce: int | str = Field(..., description="Schnorr nonce R")
    claimed_age: int = Field(..., description="Claimed age in years")
    threshold: int = Field(..., description="Threshold being proved")
    challenge_hash: str = Field(..., description="Hash of challenge input")

    model_config = {
        "json_schema_extra": {
            "example": {
                "nonce": "a1b2c3d4e5f6...",
                "commitment_value_hash": "sha256...",
                "commitment_public": 12345678,
                "challenge_response": 98765432,
                "public_nonce": 11111111,
                "claimed_age": 25,
                "threshold": 18,
                "challenge_hash": "sha256...",
            }
        }
    }


class VerificationResult(BaseModel):
    """Result of age verification."""
    
    verified: bool = Field(..., description="Whether verification passed")
    proof_id: str | None = Field(None, description="ID of stored proof record")
    reason: str = Field(..., description="Result explanation")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "verified": True,
                    "proof_id": "550e8400-e29b-41d4-a716-446655440000",
                    "reason": "Proof verified successfully",
                },
                {
                    "verified": False,
                    "proof_id": None,
                    "reason": "Schnorr verification failed - invalid proof",
                },
            ]
        }
    }
