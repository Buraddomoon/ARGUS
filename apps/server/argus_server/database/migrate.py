"""Apply or check migrations using the server's database connection settings."""

import sys
from argparse import ArgumentParser
from urllib.parse import quote

from alembic import command
from alembic.config import Config

from argus_server.database.session import create_database_engine
from argus_server.observability import REDACTED, redact
from argus_server.settings import Settings


def main() -> int:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--check-heads", action="store_true")
    args = parser.parse_args()

    passwords: tuple[str | None, ...] = ()
    try:
        url = Settings().postgres_url()
        passwords = (url.password, *url.normalized_query.get("password", ()))
        engine = create_database_engine(url)
        try:
            with engine.connect() as connection:
                config = Config("alembic.ini", attributes={"connection": connection})
                if args.check_heads:
                    command.current(config, check_heads=True)
                else:
                    command.upgrade(config, "head")
        finally:
            engine.dispose()
    except Exception as error:  # noqa: BLE001 - report revision failures without a raw traceback
        message = str(error)
        for password in passwords:
            if password:
                message = message.replace(quote(password, safe=""), REDACTED)
                message = message.replace(password, REDACTED)
        action = "check revision" if args.check_heads else "upgrade to head"
        print(f"migrate: {action} failed: {redact(message)}", file=sys.stderr)
        return 1

    if not args.check_heads:
        print("migrate: upgrade to head complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
