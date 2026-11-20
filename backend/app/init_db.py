from sqlalchemy import inspect, text

from app import models  # noqa: F401
from app.core.db import Base, engine


def init_db() -> None:
    Base.metadata.create_all(engine)

    # Lightweight additive migration for existing local SQLite/Postgres databases
    inspector = inspect(engine)
    if "users" in inspector.get_table_names():
        cols = {c["name"] for c in inspector.get_columns("users")}
        with engine.begin() as conn:
            if "email" not in cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN email VARCHAR(320)"))
            if "password_hash" not in cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN password_hash VARCHAR(255)"))
            conn.execute(
                text(
                    "CREATE UNIQUE INDEX IF NOT EXISTS ix_users_email "
                    "ON users (email) WHERE email IS NOT NULL"
                )
            )


if __name__ == "__main__":
    init_db()
