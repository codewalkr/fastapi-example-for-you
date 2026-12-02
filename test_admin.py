import pytest
from fastapi.testclient import TestClient
from sqlmodel import select

from conftest import login, make_user
from db.schemas.blog_schemas import BlogPost, Comment
from db.schemas.user_schemas import User
from main import main_app
from test_authorisation import post_id_from
from test_web_views import create_post

@pytest.fixture
def admin(client, session):
    # A second test client (sharing the test database) logged in as a superuser
    make_user(session, "admin@example.com", is_superuser=True, is_author=True)
    return login(TestClient(main_app), "admin@example.com")

def test_admin_pages_need_superuser(author_client):
    for page in ("/admin", "/admin/users", "/admin/comments", "/admin/blogposts"):
        assert author_client.get(page, follow_redirects=False).headers["location"] == "/"

def test_admin_pages_render(admin):
    for page in ("/admin", "/admin/users", "/admin/comments", "/admin/blogposts"):
        assert admin.get(page).status_code == 200
    assert 'href="/admin"' in admin.get("/").text

def test_admin_updates_user_flags(admin, session):
    user = make_user(session, "jane@example.com")
    admin.post(f"/admin/users/{user.id}/update", data={"is_active": "on", "is_author": "on"})
    session.refresh(user)
    assert user.is_author and user.is_active and not user.is_superuser

def test_admin_cannot_lock_themselves_out(admin, session):
    me = session.exec(select(User).where(User.email == "admin@example.com")).one()
    admin.post(f"/admin/users/{me.id}/update", data={})
    admin.post(f"/admin/users/{me.id}/delete")
    session.refresh(me)
    assert me.is_superuser and me.is_active

def test_admin_approves_comments_and_unpublishes_posts(admin, session, author_client):
    post_id = post_id_from(create_post(author_client))
    author_client.post(f"/blog/{post_id}/comment", data={"comment": "Nice"})
    comment = session.exec(select(Comment)).one()

    admin.post(f"/admin/comments/{comment.id}/update", data={"approved": "on"})
    admin.post(f"/admin/blogposts/{post_id}/update", data={})
    session.refresh(comment)
    assert comment.approved
    assert not session.get(BlogPost, post_id).published

def test_deleting_user_keeps_their_posts(admin, session, author_client, author):
    post_id = post_id_from(create_post(author_client))
    author_id = author.id
    admin.post(f"/admin/users/{author_id}/delete")
    session.expire_all()
    assert session.get(User, author_id) is None
    post = session.get(BlogPost, post_id)
    assert post is not None and post.blogpost_author_id is None
