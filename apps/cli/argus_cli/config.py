"""Resolve the readiness endpoint from the user's CLI configuration."""

import tomllib
from os import environ
from pathlib import Path

import httpx

DEFAULT_SERVER = "http://127.0.0.1:8080"


class ConfigError(ValueError):
    """The configured server or profile file is invalid."""


class UnknownProfile(ConfigError):
    """The selected profile does not exist."""


def _profile_server(profile: str) -> str:
    path = Path.home() / ".config" / "argus" / "config.toml"
    try:
        with path.open("rb") as config_file:
            config = tomllib.load(config_file)
    except FileNotFoundError:
        if profile == "default":
            return DEFAULT_SERVER
        config = {}
    except (OSError, ValueError) as error:
        raise ConfigError(
            f"Cannot read a valid TOML configuration at {str(path)!r}."
        ) from error

    profiles: object = config.get("profiles", {})
    if not isinstance(profiles, dict):
        raise ConfigError("Expected a [profiles] table in the ARGUS configuration.")
    if profile not in profiles:
        raise UnknownProfile(f"Unknown ARGUS profile {profile!r}.")
    selected: object = profiles[profile]
    server: object = selected.get("server") if isinstance(selected, dict) else None
    if not isinstance(server, str):
        raise ConfigError(f"ARGUS profile {profile!r} must set a server URL.")
    return server


def readiness_url(profile: str) -> str:
    server = environ.get("ARGUS_SERVER") or _profile_server(profile)
    try:
        url = httpx.URL(server)
    except httpx.InvalidURL as error:
        raise ConfigError(
            "Set the ARGUS server to a valid HTTP or HTTPS URL."
        ) from error
    if (
        not url.is_absolute_url
        or url.scheme not in ("http", "https")
        or url.userinfo
        or "?" in server
        or "#" in server
        or (url.port is not None and not 1 <= url.port <= 65535)
    ):
        raise ConfigError(
            "Set a valid HTTP or HTTPS server URL without credentials, a query or a fragment."
        )
    return f"{str(url).rstrip('/')}/health/ready"
