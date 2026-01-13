"""Tests for ZKP age verification."""

from datetime import date, timedelta

import pytest

from app.zkp.age import commit_dob, generate_age_proof, _compute_age
from app.zkp.verify import issue_challenge, verify_age_proof, validate_challenge


class TestAgeComputation:
    """Tests for age calculation."""

    def test_age_over_18(self):
        """Adult DOB computes correct age."""
        dob = date(2000, 1, 1)
        age = _compute_age(dob, reference_date=date(2026, 1, 8))
        assert age == 26

    def test_age_under_18(self):
        """Minor DOB computes correct age."""
        dob = date(2015, 6, 15)
        age = _compute_age(dob, reference_date=date(2026, 1, 8))
        assert age == 10

    def test_age_birthday_not_yet(self):
        """Age is one less if birthday hasn't occurred yet this year."""
        dob = date(2000, 12, 31)
        age = _compute_age(dob, reference_date=date(2026, 1, 8))
        assert age == 25  # Not 26 yet


class TestProofGeneration:
    """Tests for patient-side proof generation."""

    def test_commitment_creates_unique_values(self):
        """Each commitment has unique blinding factor."""
        dob = date(2000, 1, 1)
        commit1, blind1 = commit_dob(dob)
        commit2, blind2 = commit_dob(dob)

        assert blind1 != blind2
        assert commit1.public_commitment != commit2.public_commitment

    def test_proof_generated_for_eligible_age(self):
        """Proof is generated when age meets threshold."""
        dob = date(2000, 1, 1)  # Age 26
        commitment, blinding = commit_dob(dob)

        proof = generate_age_proof(
            dob=dob,
            blinding_factor=blinding,
            commitment=commitment,
            threshold=18,
            verifier_nonce="test-nonce-123",
        )

        assert proof is not None
        assert proof.claimed_age >= 18
        assert proof.threshold == 18

    def test_no_proof_for_ineligible_age(self):
        """Proof is None when age below threshold."""
        dob = date(2015, 1, 1)  # Age 11
        commitment, blinding = commit_dob(dob)

        proof = generate_age_proof(
            dob=dob,
            blinding_factor=blinding,
            commitment=commitment,
            threshold=18,
            verifier_nonce="test-nonce-123",
        )

        assert proof is None


class TestChallengeNonce:
    """Tests for verifier challenge issuance."""

    def test_challenge_issued_with_nonce(self):
        """Challenge contains unique nonce."""
        challenge = issue_challenge("verifier-1", threshold=18)

        assert len(challenge.nonce) == 64  # 32 bytes hex
        assert challenge.threshold == 18

    def test_challenge_consumed_on_use(self):
        """Challenge nonce is single-use."""
        challenge = issue_challenge("verifier-1", threshold=18)
        nonce = challenge.nonce

        # First validation succeeds
        result = validate_challenge(nonce)
        assert result is not None

        # Second validation fails (already consumed)
        result2 = validate_challenge(nonce)
        assert result2 is None


class TestProofVerification:
    """Tests for proof verification."""

    def test_valid_proof_passes(self):
        """Valid proof from eligible patient passes verification."""
        dob = date(2000, 1, 1)  # Age 26

        # Patient side: create commitment and proof
        commitment, blinding = commit_dob(dob)
        challenge = issue_challenge("verifier-1", threshold=18)

        proof = generate_age_proof(
            dob=dob,
            blinding_factor=blinding,
            commitment=commitment,
            threshold=18,
            verifier_nonce=challenge.nonce,
        )

        assert proof is not None

        # Verifier side: verify proof
        is_valid, reason = verify_age_proof(
            proof=proof,
            verifier_nonce=challenge.nonce,
            expected_threshold=18,
        )

        assert is_valid is True
        assert "successfully" in reason.lower()

    def test_wrong_nonce_fails(self):
        """Proof with wrong nonce fails (replay protection)."""
        dob = date(2000, 1, 1)
        commitment, blinding = commit_dob(dob)

        # Issue a challenge
        challenge = issue_challenge("verifier-1", threshold=18)

        # Generate proof with the correct nonce
        proof = generate_age_proof(
            dob=dob,
            blinding_factor=blinding,
            commitment=commitment,
            threshold=18,
            verifier_nonce=challenge.nonce,
        )

        # Try to verify with a DIFFERENT nonce
        wrong_challenge = issue_challenge("verifier-2", threshold=18)

        is_valid, reason = verify_age_proof(
            proof=proof,
            verifier_nonce=wrong_challenge.nonce,
            expected_threshold=18,
        )

        assert is_valid is False
        assert "hash" in reason.lower() or "mismatch" in reason.lower()

    def test_replay_attack_fails(self):
        """Reusing a consumed nonce fails."""
        dob = date(2000, 1, 1)
        commitment, blinding = commit_dob(dob)
        challenge = issue_challenge("verifier-1", threshold=18)

        proof = generate_age_proof(
            dob=dob,
            blinding_factor=blinding,
            commitment=commitment,
            threshold=18,
            verifier_nonce=challenge.nonce,
        )

        # First verification (consumes nonce)
        is_valid1, _ = verify_age_proof(proof, challenge.nonce, 18)
        assert is_valid1 is True

        # Replay attempt with same nonce
        # Need a new challenge since old one is consumed
        is_valid2, reason = verify_age_proof(proof, challenge.nonce, 18)
        assert is_valid2 is False
        assert "expired" in reason.lower() or "invalid" in reason.lower()
