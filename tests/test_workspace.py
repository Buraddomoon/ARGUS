"""Smoke tests for the installable Python workspace."""

from importlib import import_module
from importlib.metadata import version

import pytest


@pytest.mark.parametrize(
    "distribution",
    ["argus-server", "argus-cli", "argus-core", "argus-scanners"],
)
def test_workspace_package_is_installed(distribution: str) -> None:
    assert version(distribution)
    assert import_module(distribution.replace("-", "_"))
