def test_metrics_endpoint(client):
    client.get("/")
    client.get("/contact")
    metrics = client.get("/metrics").text
    assert "home_page_hits_total" in metrics
    assert 'http_requests_total{handler="/contact",method="GET",status="2xx"}' in metrics
