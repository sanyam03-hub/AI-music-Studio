"""Alembic environment. The app runs migrations at startup (studio.db.make_session_factory).

New migration (from backend/): uv run alembic -x url=sqlite:///path/to/scratch.db revision --autogenerate -m "..."
Then hand-check the generated file (docs/Database.md §6).
"""

from alembic import context
from sqlalchemy import create_engine

from studio.db import Base

config = context.config
connection = config.attributes.get("connection")

if connection is None:
    url = context.get_x_argument(as_dictionary=True).get("url") or config.get_main_option("sqlalchemy.url")
    connection = create_engine(url).connect()

# render_as_batch: SQLite can't ALTER most columns in place, so Alembic copies the table.
context.configure(connection=connection, target_metadata=Base.metadata, render_as_batch=True)
with context.begin_transaction():
    context.run_migrations()
