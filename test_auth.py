import datetime

import jwt

from config.settings import settings
from conftest import login, make_user
from db.schemas.user_schemas import UserIn

NEW_USER = UserIn.model_json_schema()["example"] | {"password": "changeme123"}

def test_create_user_api_hashes_password(client, session):
    response = client.post("/api/v1/auth/create/user", json=NEW_USER)
    assert response.status_code == 201
    body = response.json()
    assert "password" not in body and "hashed_password" not in body

    from db.schemas.user_schemas import User
    user = session.get(User, __import__("uuid").UUID(body["id"]))
    assert user.hashed_password.startswith("$argon2id$")

def test_duplicate_email_is_rejected(client):
    client.post("/api/v1/auth/create/user", json=NEW_USER)
    assert client.post("/api/v1/auth/create/user", json=NEW_USER).status_code == 409

def test_token_api(client, author):
    ok = client.post("/api/v1/auth/token", data={"username": author.email, "password": "password123"})
    assert ok.status_code == 200 and ok.json()["token_type"] == "bearer"
    bad = client.post("/api/v1/auth/token", data={"username": author.email, "password": "wrong"})
    assert bad.status_code == 401

def test_login_sets_secure_cookie_flags(client, author):
    response = client.post("/auth/login", data={"username": author.email, "password": "password123"},
                           follow_redirects=False)
    assert response.status_code == 303
    cookie = response.headers["set-cookie"]
    assert "access_token=" in cookie and "HttpOnly" in cookie and "SameSite=lax" in cookie

def test_wrong_password_shows_error(client, author):
    response = client.post("/auth/login", data={"username": author.email, "password": "nope"})
    assert response.status_code == 401
    assert "Incorrect username or password" in response.text

def test_create_page_requires_login(client):
    response = client.get("/blog/create", follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == "/auth/login"

def test_create_page_requires_author(client, session):
    make_user(session, "reader@example.com")
    login(client, "reader@example.com")
    response = client.get("/blog/create", follow_redirects=False)
    assert response.headers["location"] == "/"

def test_author_sees_create_link(author_client):
    page = author_client.get("/")
    assert 'href="/blog/create"' in page.text and "Logout" in page.text

def test_expired_or_bad_token_is_just_logged_out(client, author):
    expired = jwt.encode({"sub": str(author.id), "exp": datetime.datetime(2000, 1, 1, tzinfo=datetime.UTC)},
                         settings.CONF_AUTH_SECRET_KEY, algorithm="HS256")
    for token in (expired, "garbage"):
        client.cookies.set("access_token", token)
        page = client.get("/")
        assert page.status_code == 200 and "Login" in page.text

def test_inactive_user_is_logged_out(client, session, author):
    login(client, author.email)
    author.is_active = False
    session.add(author); session.commit()
    assert "Login" in client.get("/").text

def test_logout(author_client):
    author_client.get("/auth/logout")
    assert "Login" in author_client.get("/").text
