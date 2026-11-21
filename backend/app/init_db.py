from sqlalchemy import inspect, text

from app import models  # noqa: F401
from app.core.db import Base, engine


def init_db() -> None:
    Base.metadata.create_all(engine)

    # Lightweight additive migration for existing local SQLite/Postgres databases
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    is_postgres = engine.dialect.name == "postgresql"

    with engine.begin() as conn:
        if "users" in tables:
            cols = {c["name"] for c in inspector.get_columns("users")}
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

        if "user_sessions" in tables:
            sess_cols = {c["name"] for c in inspector.get_columns("user_sessions")}
            if "expires_at" not in sess_cols:
                # Clear legacy plaintext session rows when migrating to hashed + expiring sessions
                conn.execute(text("DELETE FROM user_sessions"))
                if is_postgres:
                    conn.execute(
                        text(
                            "ALTER TABLE user_sessions "
                            "ADD COLUMN expires_at TIMESTAMP NOT NULL DEFAULT (NOW() + INTERVAL '30 days')"
                        )
                    )
                else:
                    conn.execute(
                        text(
                            "ALTER TABLE user_sessions "
                            "ADD COLUMN expires_at DATETIME"
                        )
                    )
                conn.execute(
                    text(
                        "CREATE INDEX IF NOT EXISTS ix_user_sessions_expires_at "
                        "ON user_sessions (expires_at)"
                    )
                )

        if "user_cards" in tables:
            conn.execute(
                text(
                    "CREATE UNIQUE INDEX IF NOT EXISTS uq_user_cards_user_card "
                    "ON user_cards (user_id, card_id)"
                )
            )


if __name__ == "__main__":
    init_db()
