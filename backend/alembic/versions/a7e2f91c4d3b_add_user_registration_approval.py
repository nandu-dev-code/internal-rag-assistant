"""add_user_registration_approval_workflow

Revision ID: a7e2f91c4d3b
Revises: d116d64c8f5f
Create Date: 2026-12-01 15:35:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a7e2f91c4d3b'
down_revision: Union[str, Sequence[str], None] = 'd116d64c8f5f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema with two-stage registration approval fields on users."""
    op.add_column('users', sa.Column('approval_status', sa.String(length=30), nullable=False, server_default='approved'))
    op.add_column('users', sa.Column('requested_role', sa.String(length=50), nullable=True))
    op.add_column('users', sa.Column('hr_approved_by_user_id', sa.String(length=36), nullable=True))
    op.add_column('users', sa.Column('hr_approved_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('users', sa.Column('admin_approved_by_user_id', sa.String(length=36), nullable=True))
    op.add_column('users', sa.Column('admin_approved_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('users', sa.Column('rejection_reason', sa.Text(), nullable=True))
    op.create_index(op.f('ix_users_approval_status'), 'users', ['approval_status'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_users_approval_status'), table_name='users')
    op.drop_column('users', 'rejection_reason')
    op.drop_column('users', 'admin_approved_at')
    op.drop_column('users', 'admin_approved_by_user_id')
    op.drop_column('users', 'hr_approved_at')
    op.drop_column('users', 'hr_approved_by_user_id')
    op.drop_column('users', 'requested_role')
    op.drop_column('users', 'approval_status')
