import os
import sys
from logging.config import fileConfig

from sqlalchemy import create_engine, pool
from alembic import context

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.core.config import get_settings
from app.models import Base

config = context.config

if config.config_file_name is not None and not config.attributes.get("quiet_embedded"):
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def get_url() -> str:
    url = config.get_main_option("sqlalchemy.url")
    if not url:
        url = get_settings().DATABASE_URL
    return str(url)


def run_migrations_offline() -> None:
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    def configure(connection):
        context.configure(connection=connection, target_metadata=target_metadata, compare_type=True,
            include_object=lambda obj, name, kind, reflected, compare_to:
                not (config.attributes.get("tenant_only") and kind == "table" and name == "workspaces"))
        with context.begin_transaction():
            context.run_migrations()
    connection = config.attributes.get("connection")
    if connection is not None:
        configure(connection)
    else:
        connectable = create_engine(get_url(), poolclass=pool.NullPool)
        with connectable.connect() as connection:
            configure(connection)
        connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
