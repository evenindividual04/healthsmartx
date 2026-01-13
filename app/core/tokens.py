"""JWT token issuance for access control."""

from datetime import timedelta

import jwt

from app.core.config import settings
from app.core.time import utc_now


def create_access_token(
    patient_id: str,
    bundle_type: str,
    region: str,
    expires_minutes: int | None = None,
) -> str:
    """
    Create a signed, short-lived access token.

    Token includes:
    - patient_id: The patient whose data can be accessed
    - bundle_type: The scope of data access (e.g., "diabetes")
    - region: The data storage region
    - exp: Expiration timestamp
    - iat: Issued at timestamp
    """
    expire_delta = timedelta(
        minutes=expires_minutes or settings.access_token_expire_minutes
    )
    now = utc_now()
    expire = now + expire_delta

    payload = {
        "patient_id": patient_id,
        "bundle_type": bundle_type,
        "region": region,
        "exp": expire,
        "iat": now,
    }

    return jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def decode_access_token(token: str) -> dict:
    """
    Decode and verify an access token.

    Raises jwt.InvalidTokenError if token is invalid or expired.
    """
    return jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
    )
