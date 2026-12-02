import uuid

from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import EmailStr
from sqlmodel import Session

from api.auth_apis import is_user
from api.captcha_apis import create_captcha, verify_captcha
from config.settings import settings
from db.db import get_session_db
from mail.sendmail import send_email_or_500

router = APIRouter()

templates = Jinja2Templates('web/templates')

# Contact Form
@router.get('/contact', response_class=HTMLResponse, status_code=status.HTTP_200_OK)
def contact_get_view(*, request: Request, session: Session = Depends(get_session_db)):

    context = {
        "page": "contact",
        "captcha_id": create_captcha(session).id,
        "user": is_user(request, session),
    }

    return templates.TemplateResponse(request, 'contact_form.html', {'context': context})

@router.post('/contact', response_class=HTMLResponse)
def contact_post_view(*,
                      request: Request,
                      name: str = Form(...),
                      email: EmailStr = Form(...),
                      message: str = Form(...),
                      captcha_id: uuid.UUID = Form(...),
                      captcha_text: str = Form(...),
                      session: Session = Depends(get_session_db)):

    if not verify_captcha(id=captcha_id, text=captcha_text, session=session):
        # Back to the form, keeping what was typed, with a fresh CAPTCHA
        context = {
            "page": "contact",
            "name": name,
            "email": email,
            "message": message,
            "captcha_id": create_captcha(session).id,
            "error_message": "The CAPTCHA text didn't match, please try again.",
            "user": is_user(request, session),
        }
        return templates.TemplateResponse(request, 'contact_form.html', {'context': context},
                                          status_code=status.HTTP_400_BAD_REQUEST)

    name = " ".join(name.split())  # no line breaks: the name goes in the email's subject line
    body = (f"You have a message from {name} <{email}>.\n\n"
            f"{message}\n\n"
            f"Sent from the contact form at {settings.CONF_MAIN_DOMAIN}")
    send_email_or_500(subject=f"Contact form message from {name}",
                      body=body,
                      recipients=[settings.CONF_MAIL_CONTACT_TO],
                      reply_to=[email])

    context = {
        "page": "contact",
        "user": is_user(request, session),
    }

    return templates.TemplateResponse(request, 'message_sent.html', {'context': context})
