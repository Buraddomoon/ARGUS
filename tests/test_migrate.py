"""Check the migration entry point's failure diagnostics."""

import sys
from unittest.mock import MagicMock
from urllib.parse import quote

import pytest
from alembic import command
from argus_server.database import migrate


@pytest.mark.parametrize("url_override", [False, True])
def test_reports_migration_failure_without_password(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    url_override: bool,
) -> None:
    probe = "disposable@probe:/%"
    encoded = quote(probe, safe="")
    monkeypatch.setattr(sys, "argv", ["migrate"])
    monkeypatch.delenv("ARGUS_SECRETS_DIR", raising=False)
    monkeypatch.delenv("ARGUS_DATABASE_URL", raising=False)
    monkeypatch.setenv("ARGUS_POSTGRES_PASSWORD", probe)
    if url_override:
        monkeypatch.setenv("ARGUS_POSTGRES_PASSWORD", "unused")
        monkeypatch.setenv(
            "ARGUS_DATABASE_URL", f"postgresql+psycopg://argus:{encoded}@postgres/argus"
        )

    create_engine = MagicMock()
    upgrade = MagicMock(
        side_effect=RuntimeError(f"revision probe failed ({probe}, {encoded})")
    )
    monkeypatch.setattr(migrate, "create_database_engine", create_engine)
    monkeypatch.setattr(command, "upgrade", upgrade)

    assert migrate.main() == 1
    assert create_engine.call_args.args[0].password == probe
    assert upgrade.call_args.args[1] == "head"
    create_engine.return_value.dispose.assert_called_once_with()
    assert capsys.readouterr().err == (
        "migrate: upgrade to head failed: revision probe failed ([redacted], [redacted])\n"
    )
