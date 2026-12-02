import re
import uuid

from sqlmodel import select

from conftest import login, make_user
from db.schemas.captcha_schemas import Captcha
from db.schemas.user_schemas import AuthToken, User

def captcha_fields(client, session, url):
    captcha_id = re.search(r'name="captcha_id" value="([0-9a-f-]+)"', client.get(url).text).group(1)
    return {"captcha_id": captcha_id, "captcha_text": session.get(Captcha, uuid.UUID(captcha_id)).text}

def register(client, session, **fields):
    data = {"first_name": "Jane", "last_name": "Doe", "email": "jane@example.com",
            "password": "password123"} | captcha_fields(client, session, "/auth/register") | fields
    return client.post("/auth/register", data=data, follow_redirects=False)

def emailed_link(capsys) -> str:
    return re.search(r"https://localhost(/auth/\S+)", capsys.readouterr().out).group(1)

def test_register_verify_and_login(client, session, capsys):
    assert register(client, session).headers["location"] == "/auth/register/verify"
    user = session.exec(select(User).where(User.email == "jane@example.com")).one()
    assert not user.is_active and not user.is_member

    # Can't log in before activating
    response = client.post("/auth/login", data={"username": "jane@example.com", "password": "password123"})
    assert "activate your account" in response.text

    link = emailed_link(capsys)
    assert "Account activated" in client.get(link).text
    assert "invalid or has expired" in client.get(link).text  # single use
    login(client, "jane@example.com")

def test_register_rejects_duplicates_and_short_passwords(client, session):
    make_user(session, "jane@example.com")
    assert "already registered" in register(client, session).text
    assert "at least 8" in register(client, session, email="new@example.com", password="short").text

def test_register_needs_captcha(client, session):
    response = register(client, session, captcha_text="wrong")
    assert response.status_code == 400 and "CAPTCHA" in response.text

def test_password_reset(client, session, capsys):
    make_user(session, "jane@example.com")
    response = client.post("/auth/password/reset", data={"email": "jane@example.com"})
    assert "If that email address has an account" in response.text
    link = emailed_link(capsys)
    assert session.exec(select(AuthToken)).one().token_hash not in link  # only the hash is stored

    assert 'name="password"' in client.get(link).text
    assert "Password changed" in client.post(link, data={"password": "newpassword1"}).text
    assert "invalid or has expired" in client.post(link, data={"password": "again12345"}).text
    login(client, "jane@example.com", "newpassword1")

def test_reset_does_not_reveal_unknown_emails(client, capsys):
    response = client.post("/auth/password/reset", data={"email": "nobody@example.com"})
    assert "If that email address has an account" in response.text
    assert "Reset your password" not in capsys.readouterr().out

def test_reset_needs_a_valid_token(client, session):
    victim = make_user(session, "victim@example.com")
    # The old guide accepted a user id from the form; there's no such route now
    assert client.post("/auth/password/update", data={"user_id": str(victim.id), "password": "hacked123"}).status_code == 404
    assert client.post("/auth/password/reset/made-up-token", data={"password": "hacked123"}).status_code == 400
