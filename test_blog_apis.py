from db.schemas.blog_schemas import BlogPostIn

EXAMPLE = BlogPostIn.model_json_schema()["example"]

def test_create_and_read_blogpost(client):
    response = client.post("/api/v1/blog/create", json=EXAMPLE)
    assert response.status_code == 201
    post = response.json()
    assert post["title"] == EXAMPLE["title"]

    response = client.get(f"/api/v1/blog/{post['id']}")
    assert response.status_code == 200
    assert response.json() == post

def test_list_only_returns_published(client):
    client.post("/api/v1/blog/create", json=EXAMPLE)
    client.post("/api/v1/blog/create", json=EXAMPLE | {"title": "Draft", "published": False})
    titles = [p["title"] for p in client.get("/api/v1/blog").json()]
    assert titles == [EXAMPLE["title"]]

def test_update_blogpost(client):
    post = client.post("/api/v1/blog/create", json=EXAMPLE).json()
    response = client.put(f"/api/v1/blog/{post['id']}", json=EXAMPLE | {"title": "Updated", "published": False})
    assert response.status_code == 200
    assert response.json()["title"] == "Updated"
    assert response.json()["published"] is False

def test_delete_blogpost(client):
    post = client.post("/api/v1/blog/create", json=EXAMPLE).json()
    assert client.delete(f"/api/v1/blog/{post['id']}").status_code == 204
    assert client.get(f"/api/v1/blog/{post['id']}").status_code == 404

def test_invalid_input_is_rejected(client):
    response = client.post("/api/v1/blog/create", json={"title": "Missing fields"})
    assert response.status_code == 422
