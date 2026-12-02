import hashlib
import hmac
import json
import time

import pytest
import stripe

from api import payment_apis
from config.settings import settings
from conftest import make_user

def fake_checkout(user_id, payment_status="paid"):
    return stripe.checkout.Session.construct_from(
        {"id": "cs_test_1", "object": "checkout.session", "payment_status": payment_status,
         "client_reference_id": str(user_id)}, "sk_test")

@pytest.fixture
def stripe_returns(monkeypatch):
    def set_checkout(checkout):
        monkeypatch.setattr(payment_apis, "get_checkout_api", lambda checkout_id: checkout)
        monkeypatch.setattr("web.views.member_views.get_checkout_api", lambda checkout_id: checkout)
    return set_checkout

def test_purchase_redirects_to_stripe(author_client, monkeypatch):
    monkeypatch.setattr("web.views.member_views.create_membership_checkout_api",
                        lambda user: "https://checkout.stripe.com/pay/cs_test_1")
    response = author_client.post("/member/purchase", follow_redirects=False)
    assert response.headers["location"].startswith("https://checkout.stripe.com/")

def test_paid_checkout_makes_member(author_client, author, session, stripe_returns):
    stripe_returns(fake_checkout(author.id))
    assert "Purchase Successful" in author_client.get("/member/success?session_id=cs_test_1").text
    session.refresh(author)
    assert author.is_member

def test_unpaid_checkout_does_not(author_client, author, session, stripe_returns):
    stripe_returns(fake_checkout(author.id, payment_status="unpaid"))
    assert "Unsuccessful" in author_client.get("/member/success?session_id=cs_test_1").text
    session.refresh(author)
    assert not author.is_member

def test_someone_elses_checkout_does_not(author_client, author, session, stripe_returns):
    other = make_user(session, "other@example.com")
    stripe_returns(fake_checkout(other.id))
    author_client.get("/member/success?session_id=cs_test_1")
    session.refresh(author)
    assert not author.is_member

def signed(payload: bytes, secret: str) -> str:
    timestamp = int(time.time())
    signature = hmac.new(secret.encode(), f"{timestamp}.".encode() + payload, hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={signature}"

def test_webhook_activates_membership(client, author, session, monkeypatch):
    monkeypatch.setattr(settings, "CONF_STRIPE_WEBHOOK_SECRET", "whsec_test")
    event = {"id": "evt_1", "object": "event", "type": "checkout.session.completed",
             "data": {"object": {"id": "cs_test_1", "object": "checkout.session",
                                 "payment_status": "paid", "client_reference_id": str(author.id)}}}
    payload = json.dumps(event).encode()

    bad = client.post("/stripe/webhook", content=payload, headers={"stripe-signature": signed(payload, "wrong")})
    assert bad.status_code == 400
    ok = client.post("/stripe/webhook", content=payload, headers={"stripe-signature": signed(payload, "whsec_test")})
    assert ok.status_code == 200
    session.refresh(author)
    assert author.is_member
