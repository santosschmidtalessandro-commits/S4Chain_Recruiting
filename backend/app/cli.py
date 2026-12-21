"""Administration commands: python -m app.cli <command> --help"""

import argparse
import getpass
import json
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from pydantic import TypeAdapter, ValidationError

from app.auth import service as auth
from app.core.config import BASE_DIR
from app.core.database import get_session_factory
from app.tenders import service as tenders
from app.tenders.schemas import TenderIn


def migrate(_args: argparse.Namespace | None = None) -> None:
    """Creates or updates the database tables to the latest version."""
    config = Config(str(BASE_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BASE_DIR / "migrations"))
    command.upgrade(config, "head")


def _new_password() -> str:
    first = getpass.getpass("Password (at least 12 characters): ")
    if first != getpass.getpass("Repeat password: "):
        sys.exit("The passwords do not match.")
    return first


def create_user(args: argparse.Namespace) -> None:
    with get_session_factory()() as db:
        user = auth.create_user(db, args.username, _new_password(), role=args.role)
    print(f"User {user.username} created with role {user.role}.")


def set_password(args: argparse.Namespace) -> None:
    with get_session_factory()() as db:
        auth.set_password(db, args.username, _new_password())
    print("Password changed.")


def import_tenders(args: argparse.Namespace) -> None:
    raw = Path(args.file).read_bytes()
    try:
        notices = TypeAdapter(list[TenderIn]).validate_json(raw)
    except ValidationError as error:
        sys.exit(f"The file is not valid:\n{error}")
    with get_session_factory()() as db:
        result = tenders.import_tenders(db, notices, user=None)
    print(json.dumps(result.model_dump(), indent=2))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli", description=__doc__)
    commands = parser.add_subparsers(required=True, metavar="command")

    commands.add_parser("migrate", help="create or update the database tables").set_defaults(run=migrate)

    p = commands.add_parser("create-user", help="add a user who can sign in")
    p.add_argument("username")
    p.add_argument("--role", choices=["admin", "member"], default="admin")
    p.set_defaults(run=create_user)

    p = commands.add_parser("set-password", help="change a user's password")
    p.add_argument("username")
    p.set_defaults(run=set_password)

    p = commands.add_parser("import-tenders", help="import TED notices from a JSON file")
    p.add_argument("file", nargs="?", default=str(BASE_DIR / "data" / "tenders.json"))
    p.set_defaults(run=import_tenders)

    args = parser.parse_args(argv)
    try:
        args.run(args)
    except ValueError as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
