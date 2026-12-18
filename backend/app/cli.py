"""Administration commands: python -m app.cli <command> --help"""

import argparse
import json
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from pydantic import TypeAdapter, ValidationError

from app.core.config import BASE_DIR
from app.core.database import get_session_factory
from app.tenders import service as tenders
from app.tenders.schemas import TenderIn


def migrate(_args: argparse.Namespace | None = None) -> None:
    """Creates or updates the database tables to the latest version."""
    config = Config(str(BASE_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BASE_DIR / "migrations"))
    command.upgrade(config, "head")


def import_tenders(args: argparse.Namespace) -> None:
    raw = Path(args.file).read_bytes()
    try:
        notices = TypeAdapter(list[TenderIn]).validate_json(raw)
    except ValidationError as error:
        sys.exit(f"The file is not valid:\n{error}")
    with get_session_factory()() as db:
        result = tenders.import_tenders(db, notices)
    print(json.dumps(result.model_dump(), indent=2))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli", description=__doc__)
    commands = parser.add_subparsers(required=True, metavar="command")

    commands.add_parser("migrate", help="create or update the database tables").set_defaults(run=migrate)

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
