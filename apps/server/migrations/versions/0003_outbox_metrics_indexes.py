"""Index deliveries that contribute to retry and dead-letter counters."""

import sqlalchemy as sa
from alembic import op

revision = "0003_outbox_metrics_indexes"
down_revision = "0002_transactional_outbox"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "ix_outbox_delivery_retry_metrics",
        "outbox_delivery",
        ["event_id"],
        postgresql_where=sa.text("attempts > 1 OR dead_lettered_at IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("ix_outbox_delivery_retry_metrics", table_name="outbox_delivery")
