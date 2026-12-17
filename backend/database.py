"""Portable database setup. Demo is local; cloud is explicitly requested."""
import os
from pathlib import Path
from dotenv import load_dotenv, dotenv_values
from sqlalchemy import create_engine, URL, text, event
from sqlalchemy.orm import sessionmaker, DeclarativeBase

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
MODE = os.getenv("RECALLOPS_MODE", "demo").lower().strip()
if MODE not in {"demo", "cloud"}:
    raise RuntimeError("RECALLOPS_MODE must be demo or cloud.")

if MODE == "cloud":
    # DB_* avoids collision with operating-system USER.
    file_values = dotenv_values(ROOT / ".env")
    def setting(name):
        return os.getenv("DB_" + name) or file_values.get(name) or os.getenv(name)
    settings = {name: setting(name) for name in ("HOST", "PORT", "DATABASE", "USER", "PASSWORD")}
    if not all(settings.values()):
        raise RuntimeError("Cloud mode requires DB_HOST, DB_PORT, DB_DATABASE, DB_USER and DB_PASSWORD in .env.")
    database_url = URL.create("postgresql+psycopg", username=settings["USER"],
        password=settings["PASSWORD"], host=settings["HOST"], port=int(settings["PORT"]),
        database=settings["DATABASE"], query={"sslmode": "require", "connect_timeout": "10"})
    engine = create_engine(database_url, pool_pre_ping=True)
else:
    db_path = Path(os.getenv("RECALLOPS_LOCAL_DB", str(ROOT / "data" / "recallops.db"))).resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(URL.create("sqlite", database=str(db_path)),
                           connect_args={"timeout": 30})
    @event.listens_for(engine, "connect")
    def set_sqlite_options(connection, _):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.close()

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

def initialize_database():
    # Creates missing tables only; does not drop or replace existing cloud data.
    from backend import models
    Base.metadata.create_all(engine)

def test_database_connection():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    print(f"Database connected successfully! ({MODE})")

if __name__ == "__main__":
    # Running as a module creates a second module object; use canonical import.
    from backend.database import initialize_database, test_database_connection
    initialize_database()
    test_database_connection()
