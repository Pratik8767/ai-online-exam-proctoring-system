"""Database connection and the base class for all tables."""

from collections.abc import Iterator
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import DateTime, create_engine, event
from sqlalchemy.engine import Dialect
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.types import TypeDecorator

from app.core.config import DATA_DIR, settings

IS_SQLITE = settings.database_url.startswith("sqlite")

engine = create_engine(settings.database_url)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    """Parent class of every database model."""


class UtcDateTime(TypeDecorator):
    """Stores UTC time. SQLite and MySQL drop the timezone, so it is restored on read."""

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("Datetime must include a timezone")
        return value.astimezone(timezone.utc).replace(tzinfo=None)

    def process_result_value(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        return value.replace(tzinfo=timezone.utc) if value else None


def utc_now() -> datetime:
    """Return the current time in UTC."""
    return datetime.now(timezone.utc)


if IS_SQLITE:

    @event.listens_for(engine, "connect")
    def configure_sqlite(connection: Any, _record: Any) -> None:
        """Enable foreign keys (off by default) and reading while another request writes."""
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.close()


def create_tables() -> None:
    """Create any missing tables."""
    import app.models  # noqa: F401  Registers every model with Base

    if IS_SQLITE:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(engine)


def get_db() -> Iterator[Session]:
    """Give each request its own database session."""
    with SessionLocal() as db:
        yield db
