"""SQLite storage. Table design: docs/Database.md."""

from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import ForeignKey, Text, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


class Base(DeclarativeBase):
    pass


class ProjectRow(Base):
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(primary_key=True)
    title: Mapped[str]
    current_version: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[str]
    updated_at: Mapped[str]
    deleted_at: Mapped[str | None] = mapped_column(default=None)


class SongVersionRow(Base):
    __tablename__ = "song_versions"

    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), primary_key=True)
    version: Mapped[int] = mapped_column(primary_key=True)
    schema_version: Mapped[int]
    data: Mapped[str] = mapped_column(Text)
    created_by: Mapped[str]
    note: Mapped[str | None] = mapped_column(default=None)
    created_at: Mapped[str]


def utc_now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def make_session_factory(db_path: Path) -> sessionmaker:
    engine = create_engine(f"sqlite:///{db_path}")

    @event.listens_for(engine, "connect")
    def _pragmas(dbapi_conn, _record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    # shortcut: create_all instead of Alembic; switch to migrations before the first schema change
    Base.metadata.create_all(engine)
    return sessionmaker(engine, expire_on_commit=False)
