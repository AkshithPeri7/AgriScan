import logging
from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker
from app.config import settings

logger = logging.getLogger("agriscan.database")

_DB_URL = settings.resolved_database_url
connect_args = {}
if _DB_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False, "timeout": 30}

try:
    engine = create_engine(
        _DB_URL,
        connect_args=connect_args,
        pool_pre_ping=True
    )
except Exception as e:
    logger.warning(f"Failed to initialize database with {_DB_URL}: {e}")
    # Fallback to canonical SQLite inside backend/
    from app.config import _CANONICAL_DB_PATH
    fallback_url = f"sqlite:///{_CANONICAL_DB_PATH.as_posix()}"
    logger.info(f"Falling back to canonical SQLite at {fallback_url}")
    engine = create_engine(fallback_url, connect_args={"check_same_thread": False, "timeout": 30})

if engine.dialect.name == "sqlite":
    @event.listens_for(engine, "connect")
    def _configure_sqlite_connection(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA busy_timeout=10000")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def is_postgres() -> bool:
    return engine.dialect.name == "postgresql"

def ensure_schema_migrations(target_engine=None):
    """
    Ensures backward-compatible additive columns and tables exist for SQLite/PostgreSQL.
    Safe, idempotent, and non-destructive to existing farmer accounts.
    """
    db_engine = target_engine or engine
    try:
        import app.models.models  # ensure all models registered with Base.metadata
        Base.metadata.create_all(bind=db_engine)
        from sqlalchemy import inspect, text
        inspector = inspect(db_engine)
        tables = inspector.get_table_names()

        with db_engine.connect() as conn:
            if "users" in tables:
                columns = [c["name"] for c in inspector.get_columns("users")]
                if "password_hash" not in columns:
                    conn.execute(text("ALTER TABLE users ADD COLUMN password_hash VARCHAR(255)"))
                if "birthdate" not in columns:
                    conn.execute(text("ALTER TABLE users ADD COLUMN birthdate VARCHAR(50)"))
                if "farm_description" not in columns:
                    conn.execute(text("ALTER TABLE users ADD COLUMN farm_description TEXT"))
                if "email" not in columns:
                    conn.execute(text("ALTER TABLE users ADD COLUMN email VARCHAR(120)"))
                if "primary_crop" not in columns:
                    conn.execute(text("ALTER TABLE users ADD COLUMN primary_crop VARCHAR(50)"))
                if "state" not in columns:
                    conn.execute(text("ALTER TABLE users ADD COLUMN state VARCHAR(100)"))
                if "district" not in columns:
                    conn.execute(text("ALTER TABLE users ADD COLUMN district VARCHAR(100)"))
                if "irrigation_type" not in columns:
                    conn.execute(text("ALTER TABLE users ADD COLUMN irrigation_type VARCHAR(50)"))
                if "total_scans_completed" not in columns:
                    conn.execute(text("ALTER TABLE users ADD COLUMN total_scans_completed INTEGER"))
                # Non-destructive backfill: ensure NULL lifetime counters initialize to actual saved scan count
                if "scans" in tables:
                    conn.execute(
                        text(
                            "UPDATE users SET total_scans_completed = COALESCE("
                            "(SELECT COUNT(*) FROM scans WHERE scans.user_id = users.id), 0"
                            ") WHERE total_scans_completed IS NULL"
                        )
                    )

            if "scans" in tables:
                scan_cols = [c["name"] for c in inspector.get_columns("scans")]
                if "guest_session_id" not in scan_cols:
                    conn.execute(text("ALTER TABLE scans ADD COLUMN guest_session_id VARCHAR(64)"))

            if "guest_usages" in tables:
                guest_cols = [c["name"] for c in inspector.get_columns("guest_usages")]
                if "status" not in guest_cols:
                    conn.execute(text("ALTER TABLE guest_usages ADD COLUMN status VARCHAR(32) DEFAULT 'idle'"))
                if "last_completed_reservation_id" not in guest_cols:
                    conn.execute(text("ALTER TABLE guest_usages ADD COLUMN last_completed_reservation_id VARCHAR(64)"))

            conn.commit()
    except Exception as e:
        logger.warning(f"Schema migration check notice: {e}")

