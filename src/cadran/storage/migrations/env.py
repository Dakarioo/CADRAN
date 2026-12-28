"""Alembic environment. The connection is always supplied by ``cadran.storage.database``."""

from alembic import context

from cadran.storage.schema import Base

connection = context.config.attributes["connection"]
context.configure(
    connection=connection,
    target_metadata=Base.metadata,
    # SQLite cannot alter a column in place: Alembic rebuilds the table instead.
    render_as_batch=connection.dialect.name == "sqlite",
    compare_type=False,
)
with context.begin_transaction():
    context.run_migrations()
