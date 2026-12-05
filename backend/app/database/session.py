from __future__ import annotations

from typing import Generator

from app.core.config import get_settings
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    pass


def _build_engine(database_url: str):
    is_sqlite = database_url.startswith("sqlite")
    if is_sqlite:
        engine = create_engine(
            database_url,
            connect_args={"check_same_thread": False},
            pool_pre_ping=True,
        )

        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        return engine

    return create_engine(
        database_url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
    )


_settings = get_settings()
engine = _build_engine(_settings.DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db_schema(target_engine=None) -> None:
    """Create tables on SQLite / test DBs and ensure default platform_settings exist."""
    import app.models  # noqa: F401
    from app.models.ledger import PlatformSetting

    eng = target_engine or engine
    Base.metadata.create_all(bind=eng)
    LocalSession = sessionmaker(bind=eng, autocommit=False, autoflush=False)
    defaults = {
        "ai_enabled": True,
        "global_daily_token_cap": 400000,
        "default_interview_token_budget": 60000,
        "registration_open": True,
    }
    with LocalSession() as db:
        for k, v in defaults.items():
            if db.get(PlatformSetting, k) is None:
                db.add(PlatformSetting(key=k, value=v))
        db.commit()
