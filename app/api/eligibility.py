"""Eligibility verification API endpoints."""

import hashlib

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.models import EligibilityProof
from app.db.session import get_db
from app.ledger.writer import write_ledger_event
from app.schemas.eligibility import (
    AgeProofSubmission,
    ChallengeRequest,
    ChallengeResponse,
    VerificationResult,
)
from app.zkp.age import AgeProof, Commitment
from app.zkp.verify import NONCE_EXPIRY_SECONDS, issue_challenge, verify_age_proof

router = APIRouter(prefix="/eligibility", tags=["eligibility"])


@router.post(
    "/challenge",
    response_model=ChallengeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Request a verification challenge",
    description="""
    Issue a challenge nonce for age verification.
    
    The nonce:
    - Is single-use (consumed on verification attempt)
    - Expires after 5 minutes
    - Binds the proof to this specific verification session
    - Prevents replay attacks
    """,
)
def request_challenge(
    request: ChallengeRequest,
) -> ChallengeResponse:
    """Issue a verification challenge nonce."""
    challenge = issue_challenge(
        verifier_id=request.verifier_id,
        threshold=request.threshold,
    )
    return ChallengeResponse(
        nonce=challenge.nonce,
        threshold=challenge.threshold,
        expires_in_seconds=NONCE_EXPIRY_SECONDS,
    )


@router.post(
    "/verify/age",
    response_model=VerificationResult,
    summary="Verify an age proof",
    description="""
    Verify a Schnorr-style age proof.
    
    This endpoint:
    1. Validates the challenge nonce (replay protection)
    2. Verifies the Schnorr proof mathematically
    3. Logs the result to the audit ledger
    4. Stores verification metadata (NOT the proof itself)
    
    **Privacy guarantee**: The witness (DOB) never reaches this endpoint.
    We only receive the proof and commitment.
    """,
)
def verify_age(
    submission: AgeProofSubmission,
    db: Session = Depends(get_db),
) -> VerificationResult:
    """
    Verify an age proof submission.
    
    The proof is verified and the result is logged.
    Proof bytes are NOT stored - only metadata.
    """
    # Reconstruct proof object from submission
    # Convert string BigInts to int (JavaScript sends BigInt as string)
    commitment = Commitment(
        value_hash=submission.commitment_value_hash,
        public_commitment=int(submission.commitment_public),
    )
    proof = AgeProof(
        commitment=commitment,
        challenge_response=int(submission.challenge_response),
        public_nonce=int(submission.public_nonce),
        claimed_age=submission.claimed_age,
        threshold=submission.threshold,
        challenge_hash=submission.challenge_hash,
    )

    # Verify the proof
    is_valid, reason = verify_age_proof(
        proof=proof,
        verifier_nonce=submission.nonce,
        expected_threshold=submission.threshold,
    )

    # Log to audit ledger
    event_type = "ELIGIBILITY_VERIFIED" if is_valid else "ELIGIBILITY_FAILED"
    ledger_event = write_ledger_event(
        db=db,
        event_type=event_type,
        payload={
            "proof_type": "age",
            "threshold": submission.threshold,
            "result": is_valid,
            "reason": reason,
            # Note: We log the challenge hash, not the nonce or proof
            "challenge_hash": submission.challenge_hash,
        },
        actor_id=None,  # Anonymous verification
    )

    # Store verification metadata (NOT proof bytes)
    proof_record = EligibilityProof(
        proof_type="age",
        verifier_id="system",  # Could be extracted from challenge
        result=is_valid,
        threshold=submission.threshold,
        challenge_hash=hashlib.sha256(submission.nonce.encode()).hexdigest(),
        ledger_event_id=ledger_event.event_id,
    )
    db.add(proof_record)
    db.commit()
    db.refresh(proof_record)

    return VerificationResult(
        verified=is_valid,
        proof_id=proof_record.proof_id if is_valid else None,
        reason=reason,
    )
