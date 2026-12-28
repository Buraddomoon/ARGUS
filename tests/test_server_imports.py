"""Exercise the server import contract through the Import Linter command."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def lint_domains(
    workspace: Path, imported_layer: str, missing_initializer: str | None = None
) -> subprocess.CompletedProcess[str]:
    server = workspace / "argus_server"
    modules = server / "modules"
    assets = modules / "assets"
    projects = modules / "projects"
    assets.mkdir(parents=True)
    projects.mkdir()
    for package in (server, modules, assets, projects):
        if package.name != missing_initializer:
            (package / "__init__.py").touch()

    (projects / "repository.py").write_text("VALUE = 42\n", encoding="utf-8")
    (projects / "service.py").write_text(
        "from .repository import VALUE\n", encoding="utf-8"
    )
    (assets / "jobs.py").write_text(
        f"from argus_server.modules.projects.{imported_layer} import VALUE\n",
        encoding="utf-8",
    )

    return subprocess.run(
        [
            sys.executable,
            "-c",
            "from importlinter.cli import lint_imports_command; lint_imports_command()",
            "--config",
            str(ROOT / "pyproject.toml"),
        ],
        cwd=workspace,
        env={**os.environ, "PYTHONPATH": os.pathsep.join(map(str, (workspace, ROOT)))},
        capture_output=True,
        text=True,
        check=False,
    )


def test_cross_domain_repository_import_fails(tmp_path: Path) -> None:
    result = lint_domains(tmp_path, "repository")
    assert result.returncode == 1, result.stdout + result.stderr
    assert "argus_server.modules.assets.jobs:1" in result.stdout
    assert "argus_server.modules.projects.repository" in result.stdout


def test_cross_domain_service_import_passes(tmp_path: Path) -> None:
    result = lint_domains(tmp_path, "service")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "1 kept, 0 broken" in result.stdout


@pytest.mark.parametrize("missing_package", ["assets", "projects"])
def test_missing_domain_initializer_fails(tmp_path: Path, missing_package: str) -> None:
    result = lint_domains(tmp_path, "repository", missing_package)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "Missing package initializer:" in result.stdout
    assert str(Path(missing_package) / "__init__.py") in result.stdout
