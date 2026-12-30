"""Index idempotency response snapshots for expiry cleanup."""

from alembic import op
from sqlalchemy import text

revision = "0005_idempotency_snapshot_expiry"
down_revision = "0004_idempotency_receipts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "ix_idempotency_receipt_snapshot_expiry",
        "idempotency_receipt",
        ["replay_until"],
        postgresql_where=text("original_body IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index(
        "ix_idempotency_receipt_snapshot_expiry", table_name="idempotency_receipt"
    )
