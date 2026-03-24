"""Database setup — SQLAlchemy engine + session. Supports Supabase PostgreSQL and SQLite fallback."""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from config import settings

db_url = settings.database_url

# Detect if we're using SQLite (local dev) or PostgreSQL (Supabase)
is_sqlite = "sqlite" in db_url

if is_sqlite:
    engine = create_engine(
        db_url,
        connect_args={"check_same_thread": False},
    )
else:
    engine = create_engine(
        db_url,
        pool_pre_ping=True,       # Auto-reconnect if Supabase drops idle connections
        pool_size=10,             # Connection pool for concurrent requests
        max_overflow=20,
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """FastAPI dependency — yields a DB session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Create all tables in the database."""
    from models import User, PlatformConnection, Campaign, PostRecord  # noqa
    Base.metadata.create_all(bind=engine)
    db_label = db_url.split("@")[-1] if "@" in db_url else "local SQLite"
    print(f"Database initialized: {db_label}")
