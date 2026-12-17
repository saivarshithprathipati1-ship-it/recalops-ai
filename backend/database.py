
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, URL, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase

# Load environment variables from the project root
load_dotenv()

# Read Supabase credentials from .env
HOST = os.getenv("HOST")
PORT = os.getenv("PORT")
DATABASE = os.getenv("DATABASE")
USER = os.getenv("USER")
PASSWORD = os.getenv("PASSWORD")

# Check whether all credentials are available
if not all([HOST, PORT, DATABASE, USER, PASSWORD]):
    raise RuntimeError(
        "Missing database credentials. Check your root .env file."
    )

# Create PostgreSQL connection URL
database_url = URL.create(
    drivername="postgresql+psycopg",
    username=USER,
    password=PASSWORD,
    host=HOST,
    port=int(PORT),
    database=DATABASE,
    query={"sslmode": "require"}
)

# Create SQLAlchemy engine
engine = create_engine(
    database_url,
    pool_pre_ping=True,
    echo=False
)

# Create database sessions
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)

# Base class for SQLAlchemy models
class Base(DeclarativeBase):
    pass


# Test Supabase database connection
def test_database_connection():
    try:
        with engine.connect() as connection:
            result = connection.execute(
                text("SELECT current_database(), NOW()")
            )

            database, server_time = result.fetchone()

            print("Database connected successfully!")
            print("Database:", database)
            print("Server time:", server_time)

    except Exception as error:
        print("Database connection failed!")
        print("Error:", error)
        raise


if __name__ == "__main__":
    test_database_connection()
