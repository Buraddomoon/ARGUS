"""${message}.

Revision ID: ${up_revision}
Revises: ${down_revision | comma,n}
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
${imports if imports else ""}

revision: str = ${repr(up_revision)}
down_revision: str | Sequence[str] | None = ${repr(down_revision)}
branch_labels: str | Sequence[str] | None = ${repr(branch_labels)}
depends_on: str | Sequence[str] | None = ${repr(depends_on)}


def upgrade() -> None:
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
<%
    # An empty autogenerate result contains comments and a pass statement.
    lines = (downgrades or "").splitlines()
    has_operations = any(
        line not in ("", "pass") and not line.startswith("#")
        for line in map(str.strip, lines)
    )
%>
% if has_operations:
    ${downgrades}
% else:
    raise NotImplementedError(
        "Implement the reverse operations or explain why this migration is irreversible."
    )
% endif
