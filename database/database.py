"""
Database connection and initialization
"""

import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool
from sqlalchemy.exc import SQLAlchemyError
from .models import Base

# Database configuration from environment
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///recruitment_system.db")
POOL_SIZE = int(os.getenv("DATABASE_POOL_SIZE", "20"))
MAX_OVERFLOW = int(os.getenv("DATABASE_MAX_OVERFLOW", "10"))
POOL_TIMEOUT = int(os.getenv("DATABASE_POOL_TIMEOUT", "30"))

# Create engine based on database type
if DATABASE_URL.startswith('sqlite'):
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False}
    )
else:
    engine = create_engine(
        DATABASE_URL,
        poolclass=QueuePool,
        pool_size=POOL_SIZE,
        max_overflow=MAX_OVERFLOW,
        pool_timeout=POOL_TIMEOUT,
        pool_pre_ping=True
    )

# Create session factory
SessionLocal = sessionmaker(bind=engine)

def init_database():
    """Initialize database and create tables"""
    try:
        Base.metadata.create_all(bind=engine)
        # Test connection
        with SessionLocal() as session:
            session.execute(text("SELECT 1"))
            session.commit()
        print("Database initialized successfully")
    except SQLAlchemyError as e:
        print(f"Database initialization error: {e}")
        raise
    except Exception as e:
        print(f"Unexpected error during database initialization: {e}")
        raise

def get_db():
    """Get database session as context manager"""
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        print(f"Session error: {e}")
        db.rollback()
        raise
    finally:
        db.close()

def get_db_session():
    """Get direct database session"""
    try:
        db = SessionLocal()
        return db
    except SQLAlchemyError as e:
        print(f"Failed to create database session: {e}")
        raise
