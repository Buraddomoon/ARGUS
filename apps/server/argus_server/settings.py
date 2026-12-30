"""Environment and file-backed configuration for the API."""

from os import getenv
from re import fullmatch
from typing import Annotated

from pydantic import AnyHttpUrl, Field, RedisDsn, SecretStr, field_validator
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SecretsSettingsSource,
    SettingsConfigDict,
)
from sqlalchemy import URL, make_url
from sqlalchemy.exc import ArgumentError


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="ARGUS_", env_ignore_empty=True, hide_input_in_errors=True
    )

    database_url: SecretStr | None = None
    postgres_host: str = "localhost"
    postgres_user: str = "argus"
    postgres_db: str = "argus"
    postgres_password: SecretStr = SecretStr("")
    redis_url: Annotated[RedisDsn, Field(repr=False)] = RedisDsn(
        "redis://localhost:6379/0"
    )
    web_origin: AnyHttpUrl | None = None
    cursor_signing_key: SecretStr | None = None

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        return (
            init_settings,
            env_settings,
            SecretsSettingsSource(
                settings_cls, secrets_dir=getenv("ARGUS_SECRETS_DIR") or None
            ),
        )

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value: SecretStr | None) -> SecretStr | None:
        if value is None:
            return None
        try:
            url = make_url(value.get_secret_value())
        except ArgumentError, ValueError:
            raise ValueError("Use a valid PostgreSQL connection URL.") from None
        if url.drivername not in {"postgresql", "postgresql+psycopg"}:
            raise ValueError("Use a PostgreSQL connection URL with the psycopg driver.")
        return value

    @field_validator("web_origin")
    @classmethod
    def validate_web_origin(cls, value: AnyHttpUrl | None) -> AnyHttpUrl | None:
        if value is not None and (
            value.path != "/"
            or value.query is not None
            or value.fragment is not None
            or value.username is not None
            or value.password is not None
        ):
            raise ValueError("Use a web origin containing only scheme, host and port.")
        return value

    @field_validator("cursor_signing_key")
    @classmethod
    def validate_cursor_signing_key(cls, value: SecretStr | None) -> SecretStr | None:
        if value is not None and not fullmatch(
            r"[0-9a-fA-F]{64}", value.get_secret_value()
        ):
            raise ValueError(
                "Use a cursor signing key encoded as 64 hexadecimal characters."
            )
        return value

    def postgres_url(self) -> URL:
        if self.database_url is not None:
            return make_url(self.database_url.get_secret_value())
        return URL.create(
            "postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            database=self.postgres_db,
        )
