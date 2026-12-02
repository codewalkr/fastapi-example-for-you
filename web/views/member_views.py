from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session

from api.auth_apis import is_user
from api.payment_apis import create_membership_checkout_api, fulfil_membership_api, get_checkout_api
from db.db import get_session_db

router = APIRouter()

templates = Jinja2Templates('web/templates')

def member_page(request: Request, user, title: str, message: str | None = None):
    context = {
        "page": "member",
        "user": user,
        "title": title,
        "message": message,
    }
    return templates.TemplateResponse(request, 'member.html', {'context': context})

@router.get('/member', response_class=HTMLResponse, status_code=status.HTTP_200_OK)
def member_view(*, request: Request, session: Session = Depends(get_session_db)):
    current_user = is_user(request, session)
    if current_user is None:
        return RedirectResponse(url='/auth/login', status_code=status.HTTP_303_SEE_OTHER)
    return member_page(request, current_user, "Membership")

@router.post('/member/purchase')
def member_purchase_view(*, request: Request, session: Session = Depends(get_session_db)):
    current_user = is_user(request, session)
    if current_user is None:
        return RedirectResponse(url='/auth/login', status_code=status.HTTP_303_SEE_OTHER)
    if current_user.is_member:
        return RedirectResponse(url='/member', status_code=status.HTTP_303_SEE_OTHER)
    return RedirectResponse(create_membership_checkout_api(current_user), status_code=status.HTTP_303_SEE_OTHER)

@router.get('/member/success', response_class=HTMLResponse, status_code=status.HTTP_200_OK)
def member_success_view(*, request: Request, session_id: str = "", session: Session = Depends(get_session_db)):
    current_user = is_user(request, session)
    if current_user is None:
        return RedirectResponse(url='/auth/login', status_code=status.HTTP_303_SEE_OTHER)

    # Ask Stripe, rather than trusting the URL: was it paid, and by this user?
    checkout = get_checkout_api(session_id) if session_id else None
    if checkout and checkout.client_reference_id == str(current_user.id) \
            and fulfil_membership_api(checkout, session):
        return member_page(request, current_user, "Purchase Successful",
                           "Thank you for purchasing. Your membership is active.")
    return member_page(request, current_user, "Purchase Unsuccessful",
                       "We couldn't confirm this payment. If you were charged, your membership "
                       "will be activated shortly, or please contact us.")

@router.get('/member/cancel', response_class=HTMLResponse, status_code=status.HTTP_200_OK)
def member_cancel_view(*, request: Request, session: Session = Depends(get_session_db)):
    current_user = is_user(request, session)
    if current_user is None:
        return RedirectResponse(url='/auth/login', status_code=status.HTTP_303_SEE_OTHER)
    return member_page(request, current_user, "Purchase Cancelled", "Your purchase was cancelled.")
