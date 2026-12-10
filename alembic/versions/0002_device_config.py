"""Add device_config table.

Revision ID: 0002_device_config
Revises: 0001_initial
Create Date: 2026-12-10
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_device_config"
down_revision: Union[str, None] = "0001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "device_config",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("broker_host", sa.String(length=255), nullable=False),
        sa.Column("broker_port", sa.Integer(), nullable=False),
        sa.Column("broker_username", sa.String(length=255), nullable=True),
        sa.Column("broker_password", sa.String(length=255), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("device_config")
