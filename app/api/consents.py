"""Consent management API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.consent.service import ConsentNotFoundError, ConsentService
from app.db.session import get_db
from app.schemas.consent import ConsentCreate, ConsentDetail, ConsentResponse

router = APIRouter(prefix="/consents", tags=["consents"])


@router.post(
    "",
    response_model=ConsentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new consent",
    description="Creates a new consent record and logs a CONSENT_GRANTED event to the ledger.",
)
def create_consent(
    request: ConsentCreate,
    db: Session = Depends(get_db),
) -> ConsentResponse:
    """Create a new patient consent."""
    service = ConsentService(db)
    consent = service.create_consent(
        patient_id=request.patient_id,
        grantee_id=request.grantee_id,
        scopes=request.scopes,
        expires_at=request.expires_at,
    )
    return ConsentResponse(consent_id=consent.consent_id, status="granted")


@router.post(
    "/{consent_id}/revoke",
    response_model=ConsentResponse,
    summary="Revoke a consent",
    description="Marks a consent as revoked and logs a CONSENT_REVOKED event to the ledger.",
)
def revoke_consent(
    consent_id: str,
    db: Session = Depends(get_db),
) -> ConsentResponse:
    """Revoke an existing consent."""
    service = ConsentService(db)
    try:
        service.revoke_consent(consent_id)
        return ConsentResponse(consent_id=consent_id, status="revoked")
    except ConsentNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Consent {consent_id} not found",
        )


@router.get(
    "/{consent_id}",
    response_model=ConsentDetail,
    summary="Get consent details",
)
def get_consent(
    consent_id: str,
    db: Session = Depends(get_db),
) -> ConsentDetail:
    """Get details of a specific consent."""
    service = ConsentService(db)
    consent = service.get_consent(consent_id)
    if consent is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Consent {consent_id} not found",
        )
    return ConsentDetail.model_validate(consent)
