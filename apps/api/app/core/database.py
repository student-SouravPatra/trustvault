import os
from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from apps.api.app.core.config import get_settings


class Base(DeclarativeBase):
    pass


def _make_engine(db_url: str):
    is_sqlite = db_url.startswith("sqlite")
    if is_sqlite:
        if ":///" in db_url and ":memory:" not in db_url:
            path = db_url.split(":///", 1)[1]
            parent = os.path.dirname(path)
            if parent:
                os.makedirs(parent, exist_ok=True)
        eng = create_engine(db_url, connect_args={"check_same_thread": False}, future=True)

        @event.listens_for(eng, "connect")
        def _set_sqlite_pragma(dbapi_conn, _):
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        return eng
    return create_engine(db_url, pool_pre_ping=True, future=True)


settings = get_settings()
engine = _make_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create tables if they do not exist (Alembic manages versioned schema in prod)."""
    import apps.api.app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
