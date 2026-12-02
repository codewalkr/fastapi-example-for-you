import io
from pathlib import Path

from PIL import Image

from config.settings import settings
from db.schemas.blog_schemas import BlogPostIn

EXAMPLE = BlogPostIn.model_json_schema()["example"]

def make_image(size=(800, 600), fmt="PNG") -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, "steelblue").save(buffer, fmt)
    return buffer.getvalue()

def create_post(client, **fields):
    data = {"title": "My post", "teaser": "A teaser", "content": "# Hello\n\nSome **bold** text.",
            "published": "on"} | fields
    files = {"cover_image": ("../../evil name.png", make_image(), "image/png")}
    return client.post("/blog/create", data=data, files=files, follow_redirects=False)

def test_home_page_lists_posts(client):
    client.post("/api/v1/blog/create", json=EXAMPLE)
    response = client.get("/")
    assert response.status_code == 200
    assert EXAMPLE["title"] in response.text

def test_create_post_with_upload(author_client):
    client = author_client
    response = create_post(client)
    assert response.status_code == 303
    post_url = response.headers["location"]

    page = client.get(post_url)
    assert page.status_code == 200
    assert "<h1>Hello</h1>" in page.text
    assert "<strong>bold</strong>" in page.text

    # The upload was renamed, and cropped to the header size
    files = list(Path(settings.CONF_IMAGE_UPLOADS_FILE_PATH).iterdir())
    assert len(files) == 1 and "evil" not in files[0].name
    assert Image.open(files[0]).size == (1900, 600)

def test_markdown_is_sanitised(author_client):
    client = author_client
    response = create_post(client, content="Hi <script>alert('x')</script>")
    page = client.get(response.headers["location"])
    assert "<script>alert" not in page.text

def test_invalid_image_is_rejected(author_client):
    client = author_client
    files = {"cover_image": ("fake.png", b"not an image", "image/png")}
    data = {"title": "t", "teaser": "t", "content": "c"}
    response = client.post("/blog/create", data=data, files=files)
    assert response.status_code == 400

def test_update_keeps_image_and_unpublishes(author_client):
    client = author_client
    post_url = create_post(client).headers["location"]
    post_id = post_url.rsplit("/", 1)[1]
    original = client.get(f"/api/v1/blog/{post_id}").json()

    # Unchecked checkbox => not sent => published becomes False; no new image
    response = client.post(f"/blog/update/{post_id}", data={"title": "New title", "teaser": "t", "content": "c"},
                           follow_redirects=False)
    assert response.status_code == 303
    updated = client.get(f"/api/v1/blog/{post_id}").json()
    assert updated["title"] == "New title"
    assert updated["published"] is False
    assert updated["cover_image"] == original["cover_image"]

def test_delete_post(author_client):
    client = author_client
    post_url = create_post(client).headers["location"]
    response = client.post(post_url.replace("/blog/", "/blog/delete/"), follow_redirects=False)
    assert response.status_code == 303
    assert client.get(post_url).status_code == 404

def test_custom_404_page_for_website_only(client):
    page = client.get("/no-such-page")
    assert page.status_code == 404
    assert "Page not found" in page.text

    api = client.get("/api/v1/blog/00000000-0000-0000-0000-000000000000")
    assert api.status_code == 404
    assert api.json()["detail"].startswith("No blog post found")
