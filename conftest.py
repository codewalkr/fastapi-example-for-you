import os

# Settings are read when config.settings is first imported, so set test values first
os.environ["CONF_ENABLE_APIS"] = "true"          # the API tests need the API routes
os.environ["CONF_AUTH_COOKIE_SECURE"] = "false"  # the test client talks plain http

import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, Session, create_engine
from sqlmodel.pool import StaticPool

from config.settings import settings
from api.auth_apis import get_password_hash_api
from db.db import get_session_db
from db.schemas.user_schemas import User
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

def make_user(session, email, password="password123", **flags):
    user = User(first_name="Test", last_name="User", email=email, username=email,
                profile_image="/static/img/default_profile.png",
                hashed_password=get_password_hash_api(password), **flags)
    session.add(user)
    session.commit()
    session.refresh(user)
    return user

def login(client, email, password="password123"):
    response = client.post("/auth/login", data={"username": email, "password": password}, follow_redirects=False)
    assert response.status_code == 303, response.text
    return client

@pytest.fixture
def author(session):
    return make_user(session, "author@example.com", is_author=True)

@pytest.fixture
def author_client(client, author):
    # A test client logged in as an author
    return login(client, author.email)
