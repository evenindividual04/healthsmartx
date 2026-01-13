"""Ledger query API endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.db.models import LedgerEvent
from app.db.session import get_db
from app.ledger.verifier import ChainVerificationError, verify_ledger_chain
from app.schemas.ledger import LedgerEventResponse, LedgerVerificationResponse

router = APIRouter(prefix="/ledger", tags=["ledger"])


@router.get(
    "/events",
    response_model=list[LedgerEventResponse],
    summary="Fetch audit ledger events",
    description="Retrieve audit events with optional filtering by patient, actor, or event type.",
)
def get_ledger_events(
    patient_id: str | None = Query(None, description="Filter by patient ID"),
    actor_id: str | None = Query(None, description="Filter by actor ID"),
    event_type: str | None = Query(None, description="Filter by event type"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum events to return"),
    db: Session = Depends(get_db),
) -> list[LedgerEventResponse]:
    """
    Fetch audit ledger events with optional filtering.
    
    Events are returned in reverse chronological order (newest first).
    """
    query = db.query(LedgerEvent)

    # Apply filters based on payload content
    if patient_id:
        query = query.filter(
            LedgerEvent.payload["patient_id"].astext == patient_id
        )
    if actor_id:
        query = query.filter(LedgerEvent.actor_id == actor_id)
    if event_type:
        query = query.filter(LedgerEvent.event_type == event_type)

    events = (
        query.order_by(desc(LedgerEvent.timestamp))
        .limit(limit)
        .all()
    )

    return [LedgerEventResponse.model_validate(event) for event in events]


@router.get(
    "/verify",
    response_model=LedgerVerificationResponse,
    summary="Verify ledger chain integrity",
    description="Validates that the entire ledger chain is intact and unmodified.",
)
def verify_ledger(
    db: Session = Depends(get_db),
) -> LedgerVerificationResponse:
    """
    Verify the integrity of the hash-chained audit ledger.
    
    Returns the verification status and number of entries verified.
    """
    try:
        is_valid, entries_verified = verify_ledger_chain(db)
        return LedgerVerificationResponse(
            valid=is_valid,
            entries_verified=entries_verified,
        )
    except ChainVerificationError as e:
        return LedgerVerificationResponse(
            valid=False,
            entries_verified=0,
            error=str(e),
        )
