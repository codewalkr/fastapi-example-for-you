import os

# Settings are read when config.settings is first imported, so set test values first
os.environ["CONF_ENABLE_APIS"] = "true"  # the API tests need the API routes

import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, Session, create_engine
from sqlmodel.pool import StaticPool

from config.settings import settings
from db.db import get_session_db
from main import main_app

@pytest.fixture
def engine():
    # A fresh in-memory database for every test
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    SQLModel.metadata.create_all(engine)
    return engine

@pytest.fixture
def session(engine):
    # For tests that need to look in the database directly
    with Session(engine) as session:
        yield session

@pytest.fixture
def client(engine, tmp_path, monkeypatch):
    def get_session_override():
        with Session(engine) as session:
            yield session

    # Uploaded images go to a temporary directory rather than mnt/uploads
    monkeypatch.setattr(settings, "CONF_IMAGE_UPLOADS_FILE_PATH", f"{tmp_path}/")
    # Never send real email from tests
    monkeypatch.setattr(settings, "CONF_MAIL_DEV_MODE", True)

    main_app.dependency_overrides[get_session_db] = get_session_override
    yield TestClient(main_app)
    main_app.dependency_overrides.clear()
