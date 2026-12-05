from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from sqlmodel import Session, SQLModel, create_engine

# WICHTIG: Modelle importieren, damit SQLModel sie in der Metadata kennt
# und create_all() die Tabellen anlegen kann.
import app.models  # noqa: F401

# Pfad zur SQLite-Datenbank im Projekt-Root.
BASE_DIR = Path(__file__).resolve().parents[2]
DATABASE_PATH = BASE_DIR / "baupruef.db"
DATABASE_URL = f"sqlite:///{DATABASE_PATH}"

# Engine für lokale SQLite-Nutzung mit Thread-sicherem Zugriff für FastAPI.
engine = create_engine(
    DATABASE_URL,
    echo=False,
    connect_args={"check_same_thread": False},
)


def init_db() -> None:
    SQLModel.metadata.create_all(engine)

    from sqlalchemy import text

    table_columns = {
        "projects": "user_id",
        "documents": "user_id",
        "agent_tasks": "user_id",
        "comparison_results": "user_id",
    }
    with engine.begin() as connection:
        for table_name, column_name in table_columns.items():
            columns = connection.execute(text(f"PRAGMA table_info({table_name})")).fetchall()
            if table_name and not any(column[1] == column_name for column in columns):
                connection.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {column_name} VARCHAR DEFAULT 'default'"))
                connection.execute(text(f"CREATE INDEX IF NOT EXISTS ix_{table_name}_{column_name} ON {table_name} ({column_name})"))


@contextmanager
def get_session() -> Iterator[Session]:
    session = Session(engine)
    try:
        yield session
    finally:
        session.close()


# Beim Import wird die Datenbank initialisiert.
init_db()
