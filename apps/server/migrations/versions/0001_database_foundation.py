"""Install the PostgreSQL function shared by insert-only history triggers."""

from alembic import op

revision = "0001_database_foundation"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE FUNCTION public.argus_reject_history_mutation() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION USING ERRCODE = '55000',
                MESSAGE = TG_TABLE_SCHEMA || '.' || TG_TABLE_NAME
                    || ' is insert-only (' || TG_OP || ')';
        END;
        $$
        """
    )


def downgrade() -> None:
    op.execute("DROP FUNCTION public.argus_reject_history_mutation()")
