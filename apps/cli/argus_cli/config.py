"""Resolve the readiness endpoint from the user's CLI configuration."""

import tomllib
from os import environ
from pathlib import Path

import httpx

DEFAULT_SERVER = "http://127.0.0.1:8080"
INVALID_SERVER_URL = (
    "Set a valid HTTP or HTTPS server URL without credentials, a query or a fragment."
)


class ConfigError(ValueError):
    """The configured server or profile file is invalid."""


class UnknownProfile(ConfigError):
    """The selected profile does not exist."""


def _profile_server(profile: str) -> str:
    try:
        path = Path.home() / ".config" / "argus" / "config.toml"
    except RuntimeError as error:
        raise ConfigError(
            "Cannot determine the home directory for ARGUS profiles."
        ) from error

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


def readiness_url(profile: str | None) -> str:
    if profile is not None:
        server = _profile_server(profile)
    else:
        server = environ.get("ARGUS_SERVER") or _profile_server(
            environ.get("ARGUS_PROFILE") or "default"
        )
    try:
        url = httpx.URL(server)
        host = url.host
        labels = url.raw_host.removesuffix(b".").split(b".")
    except (httpx.InvalidURL, UnicodeError) as error:
        raise ConfigError(INVALID_SERVER_URL) from error
    if (
        not host
        or url.scheme not in ("http", "https")
        or any(not 1 <= len(label) <= 63 for label in labels)
        or url.userinfo
        or "?" in server
        or "#" in server
        or (url.port is not None and not 1 <= url.port <= 65535)
    ):
        raise ConfigError(INVALID_SERVER_URL)
    return f"{str(url).rstrip('/')}/health/ready"
