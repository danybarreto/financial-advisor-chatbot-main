import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

# =====================================================
# LOAD ENVIRONMENT VARIABLES FROM .env
# =====================================================

load_dotenv()

# =====================================================
# DATABASE CONFIGURATION
# =====================================================
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    # Fallback: Use SQLite in development if it is not configured
    DATABASE_URL = "sqlite:///./financial_advisor.db"
    print("⚠️  DATABASE_URL not configured, using local SQLite temporarily.")

# =====================================================
# SQLALCHEMY CONFIGURATION
# =====================================================
class Base(DeclarativeBase):
    pass


engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,  
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

# =====================================================
# FUNCTION get_db()
# =====================================================
def get_db():
    """
    Creates a database session and automatically closes it
    after using it in FastAPI dependencies.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
