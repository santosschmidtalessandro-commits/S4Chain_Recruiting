from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext

from app import cli
from app.core import database
from app.models import Base


def test_migrations_match_the_models(tmp_path, monkeypatch) -> None:
    engine = database.make_engine(f"sqlite:///{tmp_path / 'migrated.db'}")
    monkeypatch.setattr(database, "get_engine", lambda: engine)
    cli.migrate()
    with engine.connect() as connection:
        diff = compare_metadata(MigrationContext.configure(connection, opts={"compare_type": True}), Base.metadata)
    assert diff == []
    engine.dispose()
