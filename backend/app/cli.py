"""Administration commands: python -m app.cli <command> --help"""

import argparse
import getpass
import json
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from pydantic import TypeAdapter, ValidationError

from app import demo_data
from app.auth import service as auth
from app.core.config import BASE_DIR
from app.core.database import get_session_factory
from app.privacy import service as privacy
from app.tenders import service as tenders
from app.tenders.schemas import TenderIn


def migrate(_args: argparse.Namespace | None = None) -> None:
    """Creates or updates the database tables to the latest version."""
    config = Config(str(BASE_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BASE_DIR / "migrations"))
    command.upgrade(config, "head")


def _new_password(attempts: int = 3) -> str:
    """Asks twice for a new password. The typing stays hidden, so the length is reported on a mistake."""
    print(f"The password stays invisible while you type. Use at least {auth.MIN_PASSWORD_LENGTH} characters.")
    for _ in range(attempts):
        first = getpass.getpass("Password: ")
        try:
            auth.check_password(first)
        except ValueError as error:
            print(f"{error} You typed {len(first)}. Try again.")
            continue
        if first == getpass.getpass("Repeat password: "):
            return first
        print("The passwords do not match. Try again.")
    sys.exit("No password set.")


def ask_username() -> str:
    """Asks for a new user name until it is valid and free."""
    with get_session_factory()() as db:
        while True:
            try:
                return auth.check_new_username(db, input("User name (lower-case, no spaces, e.g. first.last): "))
            except ValueError as error:
                print(error)


def create_user(args: argparse.Namespace) -> None:
    with get_session_factory()() as db:
        username = auth.check_new_username(db, args.username)
    password = _new_password()
    with get_session_factory()() as db:
        user = auth.create_user(db, username, password, role=args.role)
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


def fetch_ted(args: argparse.Namespace) -> None:
    from app.tenders import ted

    with get_session_factory()() as db:
        try:
            result = ted.fetch(db, user=None, days=args.days)
        except ted.TedError as error:
            sys.exit(str(error))
    print(json.dumps(result.model_dump(by_alias=True), indent=2))


def purge_expired(_args: argparse.Namespace) -> None:
    """Deletes freelancers and candidates whose deletion date has passed. Suited to a daily scheduled task."""
    with get_session_factory()() as db:
        result = privacy.purge(db, user_id=None)
    print(f"Deleted {result.freelancers} freelancers and {result.candidates} candidates past their deletion date.")


def load_demo_data(_args: argparse.Namespace) -> None:
    with get_session_factory()() as db:
        result = demo_data.load(db)
    print("Loaded fictional demo data:", json.dumps(result.model_dump(by_alias=True)))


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

    p = commands.add_parser("fetch-ted", help="import current SAP notices directly from TED")
    p.add_argument("--days", type=int, default=7, choices=range(1, 91), metavar="1-90", help="last N days (default 7)")
    p.set_defaults(run=fetch_ted)

    commands.add_parser("purge-expired", help="delete people past their deletion date").set_defaults(run=purge_expired)
    commands.add_parser("load-demo-data", help="add fictional sample records to an empty database").set_defaults(
        run=load_demo_data
    )

    args = parser.parse_args(argv)
    try:
        args.run(args)
    except ValueError as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
