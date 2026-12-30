"""Detect a stale client after changing the exported API contract."""

import json
import shutil
from pathlib import Path

import pytest

from scripts import generate_clients
from scripts.export_openapi import export_openapi


@pytest.mark.integration
def test_schema_change_requires_regenerating_both_clients(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    clients = {
        generate_clients.CLI_MODELS: "CLI Python models",
        generate_clients.WEB_TYPES: "Web TypeScript types",
    }
    for path in clients:
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(generate_clients.ROOT / path, target)

    schema = json.loads(export_openapi())
    schema["components"]["schemas"]["Metadata"]["properties"]["drift_probe"] = {
        "type": "string"
    }
    monkeypatch.setattr(generate_clients, "export_openapi", lambda: json.dumps(schema))

    assert generate_clients.generate(check=True, output_root=tmp_path) == 1
    errors = capsys.readouterr().err
    assert all(f"{client} are out of date" in errors for client in clients.values())
    assert "make generate" in errors
    for path in clients:
        assert (tmp_path / path).read_bytes() == (
            generate_clients.ROOT / path
        ).read_bytes()

    assert generate_clients.generate(output_root=tmp_path) == 0
    for path in clients:
        assert "drift_probe" in (tmp_path / path).read_text(encoding="utf-8")
    assert generate_clients.generate(check=True, output_root=tmp_path) == 0

    for path, label in clients.items():
        target = tmp_path / path
        updated = target.read_bytes()
        shutil.copyfile(generate_clients.ROOT / path, target)
        assert generate_clients.generate(check=True, output_root=tmp_path) == 1
        assert capsys.readouterr().err.splitlines() == [
            f"{label} are out of date ({path}).",
            "Run `make generate` and commit the regenerated artifacts.",
        ]
        target.write_bytes(updated)
