"""Access check API endpoint."""

from typing import Union

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.consent.rules import evaluate_consent
from app.core.tokens import create_access_token
from app.db.session import get_db
from app.ledger.writer import write_ledger_event
from app.routing.region_resolver import PatientNotFoundError, resolve_patient_region
from app.schemas.access import (
    AccessCheckRequest,
    AccessDeniedResponse,
    AccessGrantedResponse,
)

router = APIRouter(prefix="/access", tags=["access"])


@router.post(
    "/check",
    response_model=Union[AccessGrantedResponse, AccessDeniedResponse],
    summary="Check access and issue token",
    description="""
    Evaluates whether a doctor/clinic has valid consent to access patient data.
    
    The backend performs:
    1. Active consent lookup
    2. Expiry check
    3. Scope validation
    4. Region resolution (only if authorized)
    5. Token issuance (only if authorized)
    6. Audit logging (always)
    """,
    responses={
        200: {
            "description": "Access evaluation result",
            "content": {
                "application/json": {
                    "examples": {
                        "granted": {
                            "summary": "Access granted",
                            "value": {
                                "allowed": True,
                                "access_token": "eyJhbGciOiJIUzI1NiIs...",
                                "region": "ca-central-1",
                            },
                        },
                        "denied": {
                            "summary": "Access denied",
                            "value": {
                                "allowed": False,
                                "reason": "No active consent exists",
                            },
                        },
                    }
                }
            },
        }
    },
)
def check_access(
    request: AccessCheckRequest,
    db: Session = Depends(get_db),
) -> Union[AccessGrantedResponse, AccessDeniedResponse]:
    """
    Check access authorization and issue token if permitted.
    
    All access attempts (successful or denied) are logged to the ledger.
    """
    # Evaluate consent
    auth_result = evaluate_consent(
        db=db,
        patient_id=request.patient_id,
        grantee_id=request.doctor_id,
        bundle_type=request.bundle_type,
    )

    if not auth_result.allowed:
        # Log denial to ledger
        write_ledger_event(
            db=db,
            event_type="ACCESS_DENIED",
            payload={
                "patient_id": request.patient_id,
                "doctor_id": request.doctor_id,
                "bundle_type": request.bundle_type,
                "reason": auth_result.denial_reason.value if auth_result.denial_reason else "Unknown",
            },
            actor_id=request.doctor_id,
        )
        
        return AccessDeniedResponse(
            allowed=False,
            reason=auth_result.denial_reason.value if auth_result.denial_reason else "Access denied",
        )

    # Resolve region (only after authorization)
    try:
        region_info = resolve_patient_region(db, request.patient_id)
    except PatientNotFoundError:
        # Log denial to ledger
        write_ledger_event(
            db=db,
            event_type="ACCESS_DENIED",
            payload={
                "patient_id": request.patient_id,
                "doctor_id": request.doctor_id,
                "bundle_type": request.bundle_type,
                "reason": "Patient not found",
            },
            actor_id=request.doctor_id,
        )
        return AccessDeniedResponse(
            allowed=False,
            reason="Patient not found",
        )

    # Issue access token
    access_token = create_access_token(
        patient_id=request.patient_id,
        bundle_type=request.bundle_type,
        region=region_info.region,
    )

    # Log success to ledger
    write_ledger_event(
        db=db,
        event_type="ACCESS_GRANTED",
        payload={
            "patient_id": request.patient_id,
            "doctor_id": request.doctor_id,
            "bundle_type": request.bundle_type,
            "region": region_info.region,
            "consent_id": auth_result.consent.consent_id if auth_result.consent else None,
        },
        actor_id=request.doctor_id,
    )

    return AccessGrantedResponse(
        allowed=True,
        access_token=access_token,
        region=region_info.region,
    )
