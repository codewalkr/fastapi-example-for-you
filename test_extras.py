from test_web_views import create_post

def test_cross_site_posts_are_refused(author_client):
    data = {"comment": "hi"}
    other_site = author_client.post("/contact", data=data, headers={"Origin": "https://evil.example"})
    assert other_site.status_code == 403
    fetch_meta = author_client.post("/contact", data=data, headers={"Sec-Fetch-Site": "cross-site"})
    assert fetch_meta.status_code == 403
    # Same origin, or no Origin header at all (non-browser clients), carry on as normal
    assert author_client.post("/auth/logout", headers={"Origin": "http://testserver"}).status_code != 403
    assert author_client.get("/", headers={"Origin": "https://evil.example"}).status_code == 200

def test_robots_and_sitemap(author_client):
    post_url = create_post(author_client, title="Indexed post").headers["location"]
    robots = author_client.get("/robots.txt").text
    assert "Disallow: /admin" in robots and "Sitemap: https://localhost/sitemap.xml" in robots
    sitemap = author_client.get("/sitemap.xml")
    assert sitemap.headers["content-type"] == "application/xml"
    assert f"<loc>https://localhost{post_url}</loc>" in sitemap.text

def test_page_titles_and_descriptions(author_client):
    post_url = create_post(author_client, title="My titled post", teaser="A great teaser").headers["location"]
    page = author_client.get(post_url).text
    assert "<title>My titled post · ExampleForYou</title>" in page
    assert '<meta name="description" content="A great teaser">' in page
    assert 'name="robots" content="noindex"' in author_client.get("/profile").text
