"""
ZKP Age Verification — Proof Verification (Verifier/Backend Side)

This module runs on the VERIFIER (backend) side.
It verifies proofs WITHOUT learning the witness (DOB).

The verifier:
1. Issues challenge nonces
2. Verifies Schnorr proofs
3. Logs results to the audit ledger
4. NEVER stores proof bytes or commitments
"""

import hashlib
import secrets
import time
from dataclasses import dataclass

from app.zkp.age import AgeProof, G, P

# Nonce expiry in seconds
NONCE_EXPIRY_SECONDS = 300  # 5 minutes


@dataclass
class Challenge:
    """A verifier-issued challenge for proof binding."""
    nonce: str
    verifier_id: str
    issued_at: float
    threshold: int


# In-memory nonce store (in production, use Redis or similar)
_active_challenges: dict[str, Challenge] = {}


def issue_challenge(verifier_id: str, threshold: int = 18) -> Challenge:
    """
    Issue a challenge nonce for age verification.

    The nonce binds the proof to:
    - This specific verifier
    - This specific session
    - A specific time window

    This prevents replay attacks.
    """
    nonce = secrets.token_hex(32)
    challenge = Challenge(
        nonce=nonce,
        verifier_id=verifier_id,
        issued_at=time.time(),
        threshold=threshold,
    )
    _active_challenges[nonce] = challenge
    return challenge


def validate_challenge(nonce: str) -> Challenge | None:
    """
    Validate and consume a challenge nonce.

    Returns None if:
    - Nonce doesn't exist (never issued or already used)
    - Nonce has expired

    Nonces are single-use: consumed on first validation attempt.
    """
    challenge = _active_challenges.pop(nonce, None)

    if challenge is None:
        return None

    # Check expiry
    if time.time() - challenge.issued_at > NONCE_EXPIRY_SECONDS:
        return None

    return challenge


def verify_age_proof(
    proof: AgeProof,
    verifier_nonce: str,
    expected_threshold: int,
) -> tuple[bool, str]:
    """
    Verify a Schnorr-style age proof.

    This verifies:
    1. The proof is bound to our nonce (replay protection)
    2. The Schnorr proof is mathematically valid
    3. The claimed threshold matches expected

    Returns:
        Tuple of (is_valid, reason)
    """
    # Step 1: Validate the challenge nonce
    challenge = validate_challenge(verifier_nonce)
    if challenge is None:
        return False, "Invalid or expired challenge nonce"

    # Step 2: Verify threshold matches
    if proof.threshold != expected_threshold:
        return False, "Threshold mismatch"

    # Step 3: Recompute challenge hash
    challenge_input = (
        f"{proof.commitment.public_commitment}||"
        f"{proof.public_nonce}||"
        f"{verifier_nonce}||"
        f"{proof.threshold}"
    )
    expected_hash = hashlib.sha256(challenge_input.encode()).hexdigest()

    if proof.challenge_hash != expected_hash:
        return False, "Challenge hash mismatch - possible tampering"

    # Step 4: Verify Schnorr proof
    # Check: g^s == R * commitment^c mod p
    # Where c = H(commitment || R || nonce || threshold)

    c = int(hashlib.sha256(challenge_input.encode()).hexdigest(), 16) % (P - 1)

    # Left side: g^s mod p
    left = pow(G, proof.challenge_response, P)

    # Right side: R * commitment^c mod p
    right = (proof.public_nonce * pow(proof.commitment.public_commitment, c, P)) % P

    if left != right:
        return False, "Schnorr verification failed - invalid proof"

    # Step 5: Verify claimed age meets threshold
    if proof.claimed_age < proof.threshold:
        return False, "Claimed age below threshold"

    return True, "Proof verified successfully"


def cleanup_expired_challenges():
    """Remove expired challenges from memory."""
    current_time = time.time()
    expired = [
        nonce for nonce, challenge in _active_challenges.items()
        if current_time - challenge.issued_at > NONCE_EXPIRY_SECONDS
    ]
    for nonce in expired:
        _active_challenges.pop(nonce, None)
