"""Record scoped idempotent creations across Redis expiry or loss."""

import sqlalchemy as sa
from alembic import op

revision = "0004_idempotency_receipts"
down_revision = "0003_outbox_metrics_indexes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "idempotency_receipt",
        sa.Column("scope_digest", sa.LargeBinary(), primary_key=True),
        sa.Column("body_digest", sa.LargeBinary(), nullable=False),
        sa.Column("resource_id", sa.Uuid(), nullable=False),
        sa.Column("status_code", sa.SmallInteger(), nullable=False),
        sa.Column("location", sa.Text(), nullable=False),
        sa.Column("original_body", sa.Text(), nullable=True),
        sa.Column("replay_until", sa.TIMESTAMP(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.execute(
        """
        DO $$ BEGIN
            LOCK TABLE idempotency_receipt IN ACCESS EXCLUSIVE MODE;
            IF EXISTS (SELECT 1 FROM idempotency_receipt) THEN
                RAISE EXCEPTION 'Cannot discard receipts for existing idempotent requests';
            END IF;
        END $$;
        """
    )
    op.drop_table("idempotency_receipt")
