"""Pydantic schemas for ledger operations."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel


class LedgerEventResponse(BaseModel):
    """Response for a single ledger event."""

    event_id: str
    timestamp: datetime
    event_type: str
    actor_id: str | None
    payload: dict[str, Any]
    payload_hash: str
    block_hash: str

    model_config = {"from_attributes": True}


class LedgerVerificationResponse(BaseModel):
    """Response for ledger chain verification."""

    valid: bool
    entries_verified: int
    error: str | None = None
