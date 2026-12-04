
from __future__ import annotations

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.security import hash_password
from app.db.base import Base
from app.api.deps import get_db
from app.main import app


# ---------------------------------------------------------
# DATABASE SAFETY
# ---------------------------------------------------------

if not settings.test_database_url:
    raise RuntimeError(
        "TEST_DATABASE_URL is missing from .env"
    )

test_url = make_url(settings.test_database_url)
development_url = make_url(settings.database_url)

if test_url.database != "vehicle_service_test_db":
    raise RuntimeError(
        "Tests are allowed only on vehicle_service_test_db"
    )

if test_url.database == development_url.database:
    raise RuntimeError(
        "Test database must be different from development database"
    )


# ---------------------------------------------------------
# TEST DATABASE ENGINE
# ---------------------------------------------------------

test_engine = create_engine(
    settings.test_database_url,
    pool_pre_ping=True,
)

TestingSessionLocal = sessionmaker(
    bind=test_engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


# ---------------------------------------------------------
# CREATE TEST TABLES
# ---------------------------------------------------------

@pytest.fixture(scope="session", autouse=True)
def create_test_database_tables():

    with test_engine.begin() as connection:
        connection.execute(
            text("CREATE EXTENSION IF NOT EXISTS vector")
        )

    Base.metadata.create_all(bind=test_engine)

    yield

    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


# ---------------------------------------------------------
# DATABASE SESSION
# ---------------------------------------------------------

@pytest.fixture()
def db():

    session = TestingSessionLocal()

    try:
        yield session
    finally:
        session.rollback()
        session.close()


# ---------------------------------------------------------
# FASTAPI TEST CLIENT
# ---------------------------------------------------------

@pytest.fixture()
def client(db):

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


# ---------------------------------------------------------
# CLEAN DATABASE FIXTURE
# ---------------------------------------------------------

@pytest.fixture()
def clean_database(db):

    tables = [
        "chat_messages",
        "chat_sessions",
        "knowledge_chunks",
        "knowledge_documents",
        "job_cards",
        "service_bookings",
        "technicians",
        "service_types",
        "vehicles",
        "customers",
        "users",
    ]

    for table in tables:
        db.execute(text(f'DELETE FROM "{table}"'))

    db.commit()

    return db


# ---------------------------------------------------------
# TEST CREDENTIALS
# ---------------------------------------------------------

@pytest.fixture()
def customer_credentials():
    return {
        "name": "Pytest Customer",
        "email": "pytest.customer@example.com",
        "password": "TestPassword@123",
    }


@pytest.fixture()
def admin_credentials():
    return {
        "name": "Pytest Admin",
        "email": "pytest.admin@example.com",
        "password": "AdminPassword@123",
    }


@pytest.fixture()
def technician_credentials():
    return {
        "name": "Pytest Technician",
        "email": "pytest.technician@example.com",
        "password": "TechnicianPassword@123",
    }
