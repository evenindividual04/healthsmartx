"""Region-aware routing and vault resolution."""

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.db.models import Patient


class PatientNotFoundError(Exception):
    """Raised when a patient is not found."""

    pass


# Default region-to-vault mapping
# In production, this would be configuration-driven
REGION_VAULT_MAP = {
    "ca-central-1": "ontario-health-vault",
    "ca-west-1": "bc-health-vault",
    "ca-east-1": "quebec-health-vault",
    "us-east-1": "us-east-vault",
    "eu-west-1": "eu-health-vault",
}

DEFAULT_VAULT = "default-vault"


@dataclass
class RegionResolution:
    """Result of region resolution."""

    region: str
    vault: str


def resolve_patient_region(db: Session, patient_id: str) -> RegionResolution:
    """
    Resolve the storage region and vault for a patient.

    The resolution is deterministic based on patient metadata only.
    No user input or request parameters influence region selection.

    Raises:
        PatientNotFoundError: If patient does not exist
    """
    patient = db.query(Patient).filter(Patient.patient_id == patient_id).first()

    if patient is None:
        raise PatientNotFoundError(f"Patient {patient_id} not found")

    region = patient.home_region
    vault = REGION_VAULT_MAP.get(region, DEFAULT_VAULT)

    return RegionResolution(region=region, vault=vault)


def get_vault_for_region(region: str) -> str:
    """Get the vault name for a given region."""
    return REGION_VAULT_MAP.get(region, DEFAULT_VAULT)
