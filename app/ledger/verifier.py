"""Ledger chain verification."""

from datetime import timezone

from sqlalchemy import asc
from sqlalchemy.orm import Session

from app.core.time import to_iso_string
from app.db.models import LedgerEvent
from app.ledger.hasher import compute_entry_hashes


class ChainVerificationError(Exception):
    """Raised when ledger chain verification fails."""

    def __init__(self, event_id: str, reason: str):
        self.event_id = event_id
        self.reason = reason
        super().__init__(f"Chain verification failed at event {event_id}: {reason}")


def _ensure_tz_aware(dt):
    """Ensure datetime is timezone-aware (SQLite returns naive datetimes)."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


class LedgerVerifier:
    """
    Verifies the integrity of the hash-chained audit ledger.

    Ensures that:
    - Each entry's payload_hash matches the computed hash of its payload
    - Each entry's block_hash correctly chains to the previous entry
    - No entries have been modified or deleted
    """

    def __init__(self, db: Session):
        self.db = db

    def verify_chain(self) -> tuple[bool, int]:
        """
        Verify the entire ledger chain.

        Returns:
            Tuple of (is_valid, entries_verified)

        Raises:
            ChainVerificationError if any verification check fails
        """
        events = (
            self.db.query(LedgerEvent)
            .order_by(asc(LedgerEvent.timestamp), asc(LedgerEvent.event_id))
            .all()
        )

        if not events:
            return True, 0

        previous_hash = None
        for i, event in enumerate(events):
            # Ensure timestamp is timezone-aware for consistent ISO format
            timestamp = _ensure_tz_aware(event.timestamp)
            timestamp_str = to_iso_string(timestamp)

            # Recompute hashes
            expected_payload_hash, expected_block_hash = compute_entry_hashes(
                event.payload, timestamp_str, previous_hash
            )

            # Verify payload hash
            if event.payload_hash != expected_payload_hash:
                raise ChainVerificationError(
                    event.event_id,
                    "Payload hash mismatch - data may have been modified",
                )

            # Verify previous_hash link
            if event.previous_hash != previous_hash:
                raise ChainVerificationError(
                    event.event_id,
                    "Previous hash link broken - chain may have been tampered",
                )

            # Verify block hash
            if event.block_hash != expected_block_hash:
                raise ChainVerificationError(
                    event.event_id,
                    "Block hash mismatch - entry may have been modified",
                )

            previous_hash = event.block_hash

        return True, len(events)


def verify_ledger_chain(db: Session) -> tuple[bool, int]:
    """Convenience function to verify the ledger chain."""
    verifier = LedgerVerifier(db)
    return verifier.verify_chain()
