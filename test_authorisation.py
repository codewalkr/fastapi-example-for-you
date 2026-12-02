import uuid

from fastapi.testclient import TestClient
from sqlmodel import select

from conftest import login, make_user
from db.schemas.blog_schemas import BlogPost, Comment
from main import main_app
from test_web_views import create_post

def post_id_from(response) -> uuid.UUID:
    return uuid.UUID(response.headers["location"].rsplit("/", 1)[1])

def test_new_post_records_its_author(author_client, author, session):
    post_id = post_id_from(create_post(author_client))
    assert session.get(BlogPost, post_id).blogpost_author_id == author.id
    page = author_client.get(f"/blog/{post_id}").text
    assert "by <img" in page and "Test User" in page

def test_other_authors_cannot_edit_or_delete(author_client, session):
    post_id = post_id_from(create_post(author_client))
    make_user(session, "other@example.com", is_author=True)
    other = login(TestClient(main_app), "other@example.com")

    assert "Edit</a>" not in other.get(f"/blog/{post_id}").text
    assert other.get(f"/blog/update/{post_id}", follow_redirects=False).headers["location"] == f"/blog/{post_id}"
    other.post(f"/blog/update/{post_id}", data={"title": "Hacked", "teaser": "t", "content": "c"})
    other.post(f"/blog/delete/{post_id}")
    session.expire_all()
    post = session.get(BlogPost, post_id)
    assert post is not None and post.title != "Hacked"

def test_comments_need_login(client, author_client):
    post_id = post_id_from(create_post(author_client))
    anonymous = TestClient(main_app)
    response = anonymous.post(f"/blog/{post_id}/comment", data={"comment": "Hi"}, follow_redirects=False)
    assert response.headers["location"] == "/auth/login"

def test_comment_shown_once_approved(author_client, author, session):
    post_id = post_id_from(create_post(author_client))
    author_client.post(f"/blog/{post_id}/comment", data={"comment": "Great post!"})
    comment = session.exec(select(Comment)).one()
    assert comment.comment_author_id == author.id and not comment.approved
    assert "Great post!" not in author_client.get(f"/blog/{post_id}").text

    comment.approved = True
    session.add(comment); session.commit()
    assert "Great post!" in author_client.get(f"/blog/{post_id}").text

def test_only_comment_owner_can_delete(author_client, session):
    post_id = post_id_from(create_post(author_client))
    author_client.post(f"/blog/{post_id}/comment", data={"comment": "Mine"})
    comment_id = session.exec(select(Comment)).one().id

    make_user(session, "reader@example.com")
    reader = login(TestClient(main_app), "reader@example.com")
    assert reader.post(f"/blog/{post_id}/comment/{comment_id}/delete").status_code == 404
    session.expire_all()
    assert session.get(Comment, comment_id) is not None

    author_client.post(f"/blog/{post_id}/comment/{comment_id}/delete")
    session.expire_all()
    assert session.get(Comment, comment_id) is None

def test_deleting_post_deletes_its_comments(author_client, session):
    post_id = post_id_from(create_post(author_client))
    author_client.post(f"/blog/{post_id}/comment", data={"comment": "Bye"})
    author_client.post(f"/blog/delete/{post_id}")
    session.expire_all()
    assert session.exec(select(Comment)).all() == []
