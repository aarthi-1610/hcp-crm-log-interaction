import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Explicitly load variables from the .env file in backend/ before reading them.
# Without this, os.getenv() only sees real OS environment variables and
# silently falls back to the SQLite default below.
load_dotenv()

# MySQL is the primary DB for this project (set via DATABASE_URL in .env).
# SQLite fallback kept only so the app can still boot with zero setup if
# DATABASE_URL isn't set.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./hcp_crm.db")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
