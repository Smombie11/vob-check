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


@contextmanager
def get_session() -> Iterator[Session]:
    session = Session(engine)
    try:
        yield session
    finally:
        session.close()


# Beim Import wird die Datenbank initialisiert.
init_db()
