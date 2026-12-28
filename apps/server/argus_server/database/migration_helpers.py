"""Operations available to PostgreSQL Alembic revisions."""

from alembic import op
from psycopg.sql import Identifier
from sqlalchemy import DDL


def _execute_table_ddl(statement: str, table_name: str, schema: str) -> None:
    qualified_table = Identifier(schema, table_name).as_string()
    # Substitute the quoted identifier without interpreting percent signs in its name.
    ddl = DDL(statement, context={"target_table": qualified_table})  # type: ignore[no-untyped-call]
    op.execute(ddl)


def create_insert_only_trigger(table_name: str, *, schema: str = "public") -> None:
    """Protect an existing table from UPDATE, DELETE and TRUNCATE."""

    _execute_table_ddl(
        "CREATE TRIGGER argus_insert_only "
        "BEFORE UPDATE OR DELETE OR TRUNCATE ON %(target_table)s "
        "FOR EACH STATEMENT EXECUTE FUNCTION public.argus_reject_history_mutation()",
        table_name,
        schema,
    )


def drop_insert_only_trigger(table_name: str, *, schema: str = "public") -> None:
    """Remove the protection when a downgrade keeps the table."""

    _execute_table_ddl(
        "DROP TRIGGER argus_insert_only ON %(target_table)s", table_name, schema
    )
