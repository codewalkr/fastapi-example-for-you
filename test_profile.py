from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

from config.settings import settings
from conftest import login, make_user
from main import main_app
from test_web_views import create_post, make_image

def test_profile_needs_login(client):
    assert client.get("/profile", follow_redirects=False).headers["location"] == "/auth/login"

def test_profile_lists_own_posts(author_client):
    create_post(author_client, title="My first post")
    page = author_client.get("/profile")
    assert page.status_code == 200 and "My first post" in page.text

def test_update_details_and_image(author_client, author, session):
    files = {"profile_image": ("me.png", make_image((500, 300)), "image/png")}
    response = author_client.post("/profile", data={"first_name": "Ada", "last_name": "Lovelace"}, files=files)
    assert "have been updated" in response.text
    session.refresh(author)
    assert author.first_name == "Ada" and author.profile_image.startswith("/uploads/")
    saved = Path(settings.CONF_IMAGE_UPLOADS_FILE_PATH) / author.profile_image.rsplit("/", 1)[1]
    assert Image.open(saved).size == (128, 128)

def test_cannot_update_another_user(author_client, session):
    other = make_user(session, "other@example.com")
    # Sending someone else's id makes no difference: the logged-in user is updated
    author_client.post("/profile", data={"id": str(other.id), "first_name": "Hacked", "last_name": "X"})
    session.refresh(other)
    assert other.first_name == "Test"

def test_change_password_needs_current_password(author_client, author):
    wrong = author_client.post("/profile/password", data={"current_password": "nope", "new_password": "newpassword1"})
    assert wrong.status_code == 400
    ok = author_client.post("/profile/password", data={"current_password": "password123", "new_password": "newpassword1"})
    assert "has been changed" in ok.text
    login(TestClient(main_app), author.email, "newpassword1")
