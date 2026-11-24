from logging.config import fileConfig

from alembic import context

from sqlalchemy import engine_from_config
from sqlalchemy import pool

from app.core.config import settings
from app.database.base import Base
from app.models.employee.employee import Employee
from app.models.role.role import Role
from app.models.employee.employee_role import EmployeeRole
from app.models.quote.quote import Quote
from app.models.quote.quote_line import QuoteLine
from app.models.position import position_registry

# Import models here so Alembic can discover their tables.
# We will add these imports when we implement the models.
# from app.models.employee.employee import Employee
# from app.models.role.role import Role
# from app.models.quote.quote import Quote
# from app.models.quote.quote_line import QuoteLine


config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)


# Load database URL from .env
config.set_main_option(
    "sqlalchemy.url",
    settings.DATABASE_URL.replace("%", "%%")
)

# Alembic reads this metadata to detect model changes.
target_metadata = Base.metadata


def run_migrations_offline():
    url = config.get_main_option("sqlalchemy.url")

    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    connectable = engine_from_config(
        config.get_section(config.config_ini_section),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()

    connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()