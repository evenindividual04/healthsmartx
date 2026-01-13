"""Append-only ledger writer."""

from datetime import timezone
from typing import Any

from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.core.time import to_iso_string, utc_now
from app.db.models import LedgerEvent
from app.ledger.hasher import compute_entry_hashes


def _ensure_tz_aware(dt):
    """Ensure datetime is timezone-aware."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


class LedgerWriter:
    """
    Writes append-only, hash-chained audit events to the ledger.

    The ledger is the system of record for trust-relevant events:
    - CONSENT_GRANTED
    - CONSENT_REVOKED
    - ACCESS_GRANTED
    - ACCESS_DENIED
    """

    def __init__(self, db: Session):
        self.db = db

    def _get_previous_hash(self) -> str | None:
        """Retrieve the block hash of the most recent ledger entry."""
        last_event = (
            self.db.query(LedgerEvent)
            .order_by(desc(LedgerEvent.timestamp), desc(LedgerEvent.event_id))
            .first()
        )
        return last_event.block_hash if last_event else None

    def write(
        self,
        event_type: str,
        payload: dict[str, Any],
        actor_id: str | None = None,
    ) -> LedgerEvent:
        """
        Write a new event to the ledger.

        The event is hash-chained to the previous entry, ensuring
        tamper-evident audit history.
        """
        timestamp = utc_now()
        # Ensure consistent timezone-aware format
        timestamp = _ensure_tz_aware(timestamp)
        timestamp_str = to_iso_string(timestamp)

        previous_hash = self._get_previous_hash()
        payload_hash, block_hash = compute_entry_hashes(
            payload, timestamp_str, previous_hash
        )

        event = LedgerEvent(
            timestamp=timestamp,
            event_type=event_type,
            actor_id=actor_id,
            payload=payload,
            payload_hash=payload_hash,
            previous_hash=previous_hash,
            block_hash=block_hash,
        )

        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)

        return event


def write_ledger_event(
    db: Session,
    event_type: str,
    payload: dict[str, Any],
    actor_id: str | None = None,
) -> LedgerEvent:
    """Convenience function to write a ledger event."""
    writer = LedgerWriter(db)
    return writer.write(event_type, payload, actor_id)
