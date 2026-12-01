"""SQLite storage. Table design: docs/Database.md."""

from datetime import UTC, datetime
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import ForeignKey, Text, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker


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


class AssetRow(Base):
    __tablename__ = "assets"

    id: Mapped[str] = mapped_column(primary_key=True)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"))
    kind: Mapped[str]
    path: Mapped[str]  # relative to the data dir
    original_name: Mapped[str | None] = mapped_column(default=None)
    sha256: Mapped[str]
    sample_rate: Mapped[int | None] = mapped_column(default=None)
    channels: Mapped[int | None] = mapped_column(default=None)
    duration_s: Mapped[float | None] = mapped_column(default=None)
    parent_asset_id: Mapped[str | None] = mapped_column(ForeignKey("assets.id"), default=None)
    job_id: Mapped[str | None] = mapped_column(default=None)
    label: Mapped[str | None] = mapped_column(default=None)
    created_at: Mapped[str]
    deleted_at: Mapped[str | None] = mapped_column(default=None)


class JobRow(Base):
    __tablename__ = "jobs"

    id: Mapped[str] = mapped_column(primary_key=True)
    project_id: Mapped[str | None] = mapped_column(ForeignKey("projects.id"), default=None)
    kind: Mapped[str]
    status: Mapped[str] = mapped_column(default="queued")
    progress: Mapped[float] = mapped_column(default=0.0)
    step: Mapped[str | None] = mapped_column(default=None)
    params: Mapped[str] = mapped_column(Text, default="{}")
    result: Mapped[str | None] = mapped_column(Text, default=None)
    error: Mapped[str | None] = mapped_column(default=None)
    device: Mapped[str | None] = mapped_column(default=None)
    created_at: Mapped[str]
    started_at: Mapped[str | None] = mapped_column(default=None)
    finished_at: Mapped[str | None] = mapped_column(default=None)


def add_song_version(
    db: Session, project: ProjectRow, data: str, schema_version: int, note: str | None, created_by: str = "user"
) -> int:
    """Append the next song version and make it current. Commits."""
    now = utc_now()
    project.current_version += 1
    project.updated_at = now
    db.add(
        SongVersionRow(
            project_id=project.id,
            version=project.current_version,
            schema_version=schema_version,
            data=data,
            created_by=created_by,
            note=note,
            created_at=now,
        )
    )
    db.commit()
    return project.current_version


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

    _migrate(engine)
    return sessionmaker(engine, expire_on_commit=False)


def _migrate(engine) -> None:
    """Bring the database up to the newest migration (src/studio/migrations)."""
    config = Config()
    config.set_main_option("script_location", str(Path(__file__).parent / "migrations"))
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
