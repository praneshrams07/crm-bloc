"""Database connection utilities for the Streamlit app."""
from __future__ import annotations

import os
from urllib.parse import quote_plus

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DEFAULT_DB_NAME = "crm"
DEFAULT_DB_HOST = "127.0.0.1"
DEFAULT_DB_USER = "root"
DEFAULT_DB_PASSWORD = ""


def build_database_url() -> str:
    """Build a MySQL SQLAlchemy URL from environment variables."""
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        return database_url

    user = os.getenv("DB_USER", DEFAULT_DB_USER)
    password = os.getenv("DB_PASSWORD", DEFAULT_DB_PASSWORD)
    host = os.getenv("DB_HOST", DEFAULT_DB_HOST)
    port = os.getenv("DB_PORT", "3306")
    db_name = os.getenv("DB_NAME", DEFAULT_DB_NAME)

    password_quoted = quote_plus(password)
    return f"mysql+mysqlconnector://{user}:{password_quoted}@{host}:{port}/{db_name}"


class Base(DeclarativeBase):
    """Declarative base for ORM models."""


def get_engine():
    """Create SQLAlchemy engine with production-friendly defaults."""
    return create_engine(
        build_database_url(),
        pool_pre_ping=True,
        pool_recycle=1800,
    )


def get_sessionmaker():
    """Return a configured session factory."""
    return sessionmaker(bind=get_engine(), autoflush=False, autocommit=False)
