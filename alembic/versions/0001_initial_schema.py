"""Initial tracks and readings schema.

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-01
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "tracks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("topic_filter", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("topic_filter", name="uq_tracks_topic_filter"),
    )
    op.create_table(
        "readings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "track_id",
            sa.Integer(),
            sa.ForeignKey("tracks.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("topic", sa.String(length=255), nullable=False),
        sa.Column("value", sa.Float(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_readings_topic_recorded_at", "readings", ["topic", "recorded_at"])
    op.create_index("ix_readings_track_recorded_at", "readings", ["track_id", "recorded_at"])


def downgrade() -> None:
    op.drop_index("ix_readings_track_recorded_at", table_name="readings")
    op.drop_index("ix_readings_topic_recorded_at", table_name="readings")
    op.drop_table("readings")
    op.drop_table("tracks")
