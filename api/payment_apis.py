import uuid

import stripe
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.concurrency import run_in_threadpool
from sqlmodel import Session

from config.settings import settings
from db.db import get_session_db
from db.schemas.user_schemas import User

router = APIRouter()

def stripe_client() -> stripe.StripeClient:
    return stripe.StripeClient(settings.CONF_STRIPE_SECRET_KEY,
                               base_addresses={"api": settings.CONF_STRIPE_API_BASE})

def create_membership_checkout_api(user: User) -> str:
    """Start a Stripe Checkout for membership. Returns the URL of Stripe's payment page."""
    checkout = stripe_client().v1.checkout.sessions.create(params={
        "mode": "payment",
        "line_items": [{"price": settings.CONF_STRIPE_PRICE, "quantity": 1}],
        "customer_email": user.email,
        # Who is paying, so the payment can be matched to the user afterwards
        "client_reference_id": str(user.id),
        # Lets customers enter promotion codes on Stripe's page
        "allow_promotion_codes": True,
        "success_url": settings.CONF_MAIN_DOMAIN + "/member/success?session_id={CHECKOUT_SESSION_ID}",
        "cancel_url": settings.CONF_MAIN_DOMAIN + "/member/cancel",
    })
    return checkout.url

def fulfil_membership_api(checkout: stripe.checkout.Session, session: Session) -> User | None:
    """Make the buyer a member, if the checkout was paid. Safe to call more than once."""
    if checkout.payment_status != "paid" or not checkout.client_reference_id:
        return None
    user = session.get(User, uuid.UUID(checkout.client_reference_id))
    if user and not user.is_member:
        user.is_member = True
        session.add(user)
        session.commit()
    return user

def get_checkout_api(checkout_id: str) -> stripe.checkout.Session | None:
    try:
        return stripe_client().v1.checkout.sessions.retrieve(checkout_id)
    except stripe.StripeError:
        return None

@router.post('/stripe/webhook', include_in_schema=False)
async def stripe_webhook_api(request: Request, session: Session = Depends(get_session_db)):
    """Stripe calls this when a checkout completes, even if the buyer never returns to the site."""
    payload = await request.body()
    try:
        event = stripe_client().construct_event(payload, request.headers.get("stripe-signature", ""),
                                                settings.CONF_STRIPE_WEBHOOK_SECRET)
    except (ValueError, stripe.SignatureVerificationError):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid webhook.")

    if event.type in ("checkout.session.completed", "checkout.session.async_payment_succeeded"):
        # The handler is async (to read the raw body), so run the database work in the thread pool
        await run_in_threadpool(fulfil_membership_api, event.data.object, session)
    return {"received": True}
