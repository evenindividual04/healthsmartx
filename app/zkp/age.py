"""
ZKP Age Verification — Proof Generation (Patient/Wallet Side)

╔══════════════════════════════════════════════════════════════════════════╗
║  IMPORTANT: This module simulates PATIENT-SIDE proof generation.         ║
║  In production, this code runs on the patient's device/wallet.           ║
║  The backend NEVER executes this code or sees the witness (DOB).         ║
╚══════════════════════════════════════════════════════════════════════════╝

For this reference implementation, age ≥ threshold is modeled as a committed
attribute validated against a server-known policy. Schnorr proofs demonstrate
knowledge of a committed value, not range predicates. This demonstrates
selective disclosure, not full range proofs.
"""

import hashlib
import secrets
from dataclasses import dataclass
from datetime import date


# Simple prime for demonstration (in production, use proper cryptographic parameters)
# This is a safe prime p where (p-1)/2 is also prime
P = 2**255 - 19  # Curve25519 prime
G = 9  # Generator


@dataclass
class Commitment:
    """A Pedersen-style commitment to a value."""
    value_hash: str  # H(value || blinding_factor)
    public_commitment: int  # g^blinding mod p


@dataclass
class AgeProof:
    """
    Schnorr-style proof of knowledge for age verification.

    This proves:
    - Prover knows the secret (DOB-derived witness)
    - Prover claims age >= threshold

    The proof does NOT mathematically prove the inequality.
    The verifier trusts the commitment structure.
    """
    commitment: Commitment
    challenge_response: int  # s = r + c*x mod (p-1)
    public_nonce: int  # R = g^r mod p
    claimed_age: int
    threshold: int
    challenge_hash: str  # Bound to verifier's nonce


def _hash_to_int(data: str) -> int:
    """Hash string data to an integer."""
    h = hashlib.sha256(data.encode()).hexdigest()
    return int(h, 16) % (P - 1)


def _compute_age(dob: date, reference_date: date | None = None) -> int:
    """Compute age in years from date of birth."""
    if reference_date is None:
        reference_date = date.today()

    age = reference_date.year - dob.year
    # Adjust if birthday hasn't occurred yet this year
    if (reference_date.month, reference_date.day) < (dob.month, dob.day):
        age -= 1
    return age


def commit_dob(dob: date) -> tuple[Commitment, int]:
    """
    Create a commitment to a date of birth.

    This runs on the PATIENT SIDE. The backend never sees the DOB.

    Returns:
        Tuple of (commitment, blinding_factor)
        The blinding_factor is the secret - keep it private!
    """
    # Generate random blinding factor
    blinding_factor = secrets.randbelow(P - 1)

    # Compute commitment: H(dob || blinding_factor)
    dob_str = dob.isoformat()
    value_hash = hashlib.sha256(
        f"{dob_str}||{blinding_factor}".encode()
    ).hexdigest()

    # Public commitment: g^blinding mod p
    public_commitment = pow(G, blinding_factor, P)

    commitment = Commitment(
        value_hash=value_hash,
        public_commitment=public_commitment,
    )

    return commitment, blinding_factor


def generate_age_proof(
    dob: date,
    blinding_factor: int,
    commitment: Commitment,
    threshold: int,
    verifier_nonce: str,
) -> AgeProof | None:
    """
    Generate a Schnorr-style proof for age verification.

    This runs on the PATIENT SIDE. The backend never executes this.

    Args:
        dob: Patient's date of birth (SECRET - never leaves device)
        blinding_factor: The secret from commitment (SECRET)
        commitment: The public commitment
        threshold: Age threshold to prove (e.g., 18)
        verifier_nonce: Challenge nonce from verifier (for replay protection)

    Returns:
        AgeProof if age >= threshold, None otherwise
    """
    # Check if patient actually meets threshold
    age = _compute_age(dob)
    if age < threshold:
        return None  # Cannot prove what isn't true

    # Schnorr proof of knowledge of blinding_factor
    # Prover shows they know x such that commitment = g^x mod p

    # Step 1: Choose random nonce r
    r = secrets.randbelow(P - 1)

    # Step 2: Compute public nonce R = g^r mod p
    public_nonce = pow(G, r, P)

    # Step 3: Compute challenge c = H(commitment || R || verifier_nonce || threshold)
    challenge_input = f"{commitment.public_commitment}||{public_nonce}||{verifier_nonce}||{threshold}"
    challenge = _hash_to_int(challenge_input)
    challenge_hash = hashlib.sha256(challenge_input.encode()).hexdigest()

    # Step 4: Compute response s = r + c * blinding_factor mod (p-1)
    challenge_response = (r + challenge * blinding_factor) % (P - 1)

    return AgeProof(
        commitment=commitment,
        challenge_response=challenge_response,
        public_nonce=public_nonce,
        claimed_age=age,
        threshold=threshold,
        challenge_hash=challenge_hash,
    )
