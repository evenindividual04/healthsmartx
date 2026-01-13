"""Initial migration - create all tables

Revision ID: 0001
Revises: 
Create Date: 2026-01-08

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0001_initial'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create patients table
    op.create_table(
        'patients',
        sa.Column('patient_id', sa.String(255), primary_key=True),
        sa.Column('home_region', sa.String(100), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )

    # Create consents table
    op.create_table(
        'consents',
        sa.Column('consent_id', sa.String(36), primary_key=True),
        sa.Column('patient_id', sa.String(255), nullable=False, index=True),
        sa.Column('grantee_id', sa.String(255), nullable=False, index=True),
        sa.Column('scopes', sa.JSON(), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('revoked', sa.Boolean(), nullable=False, default=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )

    # Create ledger_events table
    op.create_table(
        'ledger_events',
        sa.Column('event_id', sa.String(36), primary_key=True),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column('event_type', sa.String(50), nullable=False, index=True),
        sa.Column('actor_id', sa.String(255), nullable=True, index=True),
        sa.Column('payload', sa.JSON(), nullable=False),
        sa.Column('payload_hash', sa.String(64), nullable=False),
        sa.Column('previous_hash', sa.String(64), nullable=True),
        sa.Column('block_hash', sa.String(64), nullable=False),
    )

    # Create eligibility_proofs table
    op.create_table(
        'eligibility_proofs',
        sa.Column('proof_id', sa.String(36), primary_key=True),
        sa.Column('proof_type', sa.String(50), nullable=False, index=True),
        sa.Column('verifier_id', sa.String(255), nullable=False, index=True),
        sa.Column('result', sa.Boolean(), nullable=False),
        sa.Column('threshold', sa.Integer(), nullable=False),
        sa.Column('challenge_hash', sa.String(64), nullable=False),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column('ledger_event_id', sa.String(36), nullable=True),
    )


def downgrade() -> None:
    op.drop_table('eligibility_proofs')
    op.drop_table('ledger_events')
    op.drop_table('consents')
    op.drop_table('patients')
