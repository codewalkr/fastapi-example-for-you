import datetime
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import EmailStr
from sqlmodel import Session

from api.auth_apis import (AUTH_COOKIE, authenticate_user_api, check_auth_token_api, create_access_token_api,
                           create_auth_token_api, get_user_by_email_api, get_password_hash_api, is_user,
                           set_auth_cookie, set_user_password_api)
from api.captcha_apis import create_captcha, verify_captcha
from config.settings import settings
from db.db import get_session_db
from db.schemas.user_schemas import User
from mail.sendmail import send_email_or_500

router = APIRouter()

templates = Jinja2Templates('web/templates')

MIN_PASSWORD_LENGTH = 8
VERIFY_LINK_LIFETIME = datetime.timedelta(hours=24)
RESET_LINK_LIFETIME = datetime.timedelta(minutes=30)

def message_page(request: Request, title: str, message: str, status_code: int = status.HTTP_200_OK):
    context = {"page": "message", "title": title, "message": message}
    return templates.TemplateResponse(request, 'auth_message.html', {'context': context}, status_code=status_code)

# Login
@router.get('/auth/login', response_class=HTMLResponse, status_code=status.HTTP_200_OK)
def login_get_view(*, request: Request, session: Session = Depends(get_session_db)):

    if is_user(request, session):
        return RedirectResponse(url='/', status_code=status.HTTP_303_SEE_OTHER)

    context = {
        "page": "login"
    }

    return templates.TemplateResponse(request, 'login.html', {'context': context})

@router.post('/auth/login', response_class=HTMLResponse)
def login_post_view(*,
                    request: Request,
                    username: str = Form(...),
                    password: str = Form(...),
                    session: Session = Depends(get_session_db)):

    user = authenticate_user_api(username, password, session)
    if not user or not user.is_active:
        # Only say the account isn't activated once the password has proved who they are
        msg = "Please activate your account using the link we emailed you." if user \
            else "Incorrect username or password"
        context = {
            "page": "login",
            "username": username,
            "msg": msg
        }
        return templates.TemplateResponse(request, 'login.html', {'context': context},
                                          status_code=status.HTTP_401_UNAUTHORIZED)

    response = RedirectResponse(url='/', status_code=status.HTTP_303_SEE_OTHER)
    set_auth_cookie(response, create_access_token_api(user.id))
    return response

@router.get('/auth/logout')
def logout_view():
    response = RedirectResponse(url='/', status_code=status.HTTP_303_SEE_OTHER)
    response.delete_cookie(key=AUTH_COOKIE)
    return response

# Registration
@router.get('/auth/register', response_class=HTMLResponse, status_code=status.HTTP_200_OK)
def register_get_view(*, request: Request, session: Session = Depends(get_session_db)):

    if is_user(request, session):
        return RedirectResponse(url='/', status_code=status.HTTP_303_SEE_OTHER)

    context = {
        "page": "register",
        "captcha_id": create_captcha(session).id,
    }

    return templates.TemplateResponse(request, 'register.html', {'context': context})

@router.post('/auth/register', response_class=HTMLResponse)
def register_post_view(*,
                       request: Request,
                       background_tasks: BackgroundTasks,
                       first_name: str = Form(...),
                       last_name: str = Form(...),
                       email: EmailStr = Form(...),
                       password: str = Form(...),
                       captcha_id: uuid.UUID = Form(...),
                       captcha_text: str = Form(...),
                       session: Session = Depends(get_session_db)):

    error_message = None
    if not verify_captcha(id=captcha_id, text=captcha_text, session=session):
        error_message = "The CAPTCHA text didn't match, please try again."
    elif len(password) < MIN_PASSWORD_LENGTH:
        error_message = f"Please choose a password of at least {MIN_PASSWORD_LENGTH} characters."
    elif get_user_by_email_api(email, session):
        error_message = "That email address is already registered. Have you forgotten your password?"

    if error_message:
        context = {
            "page": "register",
            "first_name": first_name,
            "last_name": last_name,
            "email": email,
            "captcha_id": create_captcha(session).id,
            "error_message": error_message,
        }
        return templates.TemplateResponse(request, 'register.html', {'context': context},
                                          status_code=status.HTTP_400_BAD_REQUEST)

    # New accounts stay inactive until the email address is verified
    new_user = User(first_name=first_name, last_name=last_name, email=email, username=email,
                    profile_image="/static/img/default_profile.png", is_active=False,
                    hashed_password=get_password_hash_api(password))
    session.add(new_user)
    session.commit()

    token = create_auth_token_api(new_user.id, "verify_email", VERIFY_LINK_LIFETIME, session)
    body = (f"Hi {first_name},\n\n"
            f"Please activate your account here: {settings.CONF_MAIN_DOMAIN}/auth/verify/{token}\n\n"
            f"The link expires in 24 hours. Thank you for registering at {settings.CONF_MAIN_DOMAIN}.")
    background_tasks.add_task(send_email_or_500, subject="Activate your account", body=body, recipients=[email])

    return RedirectResponse('/auth/register/verify', status_code=status.HTTP_303_SEE_OTHER)

@router.get('/auth/register/verify', response_class=HTMLResponse, status_code=status.HTTP_200_OK)
def register_verify_view(*, request: Request):
    return message_page(request, "Registration", "Please check your email for an activation link.")

@router.get('/auth/verify/{token}', response_class=HTMLResponse)
def verify_view(*, token: str, request: Request, session: Session = Depends(get_session_db)):
    user = check_auth_token_api(token, "verify_email", session, use=True)
    if not user:
        return message_page(request, "Oops", "That activation link is invalid or has expired.",
                            status.HTTP_400_BAD_REQUEST)
    user.is_active = True
    session.add(user)
    session.commit()
    return message_page(request, "Account activated", "Thank you, your account is active. You can now log in.")

# Forgotten password
@router.get('/auth/password/reset', response_class=HTMLResponse, status_code=status.HTTP_200_OK)
def password_reset_get_view(*, request: Request):

    context = {
        "page": "reset"
    }

    return templates.TemplateResponse(request, 'reset.html', {'context': context})

@router.post('/auth/password/reset', response_class=HTMLResponse)
def password_reset_post_view(*,
                             request: Request,
                             background_tasks: BackgroundTasks,
                             email: EmailStr = Form(...),
                             session: Session = Depends(get_session_db)):
    user = get_user_by_email_api(email, session)
    if user and user.is_active:
        token = create_auth_token_api(user.id, "reset_password", RESET_LINK_LIFETIME, session)
        body = (f"Hi {user.first_name},\n\n"
                f"You can choose a new password here: {settings.CONF_MAIN_DOMAIN}/auth/password/reset/{token}\n\n"
                f"The link expires in 30 minutes. If you didn't ask to reset your password, you can ignore this email.")
        background_tasks.add_task(send_email_or_500, subject="Reset your password", body=body, recipients=[email])

    # The same answer whether or not the address has an account, so this can't be used to find out
    return message_page(request, "Reset Password",
                        "If that email address has an account, we've sent it a link to reset the password.")

@router.get('/auth/password/reset/{token}', response_class=HTMLResponse)
def password_reset_form_view(*, token: str, request: Request, session: Session = Depends(get_session_db)):
    if not check_auth_token_api(token, "reset_password", session):
        return message_page(request, "Oops", "That password reset link is invalid or has expired.",
                            status.HTTP_400_BAD_REQUEST)

    context = {
        "page": "reset",
        "token": token
    }

    return templates.TemplateResponse(request, 'reset_form.html', {'context': context})

@router.post('/auth/password/reset/{token}', response_class=HTMLResponse)
def password_reset_update_view(*,
                               token: str,
                               request: Request,
                               password: str = Form(...),
                               session: Session = Depends(get_session_db)):
    if len(password) < MIN_PASSWORD_LENGTH:
        context = {
            "page": "reset",
            "token": token,
            "error_message": f"Please choose a password of at least {MIN_PASSWORD_LENGTH} characters."
        }
        return templates.TemplateResponse(request, 'reset_form.html', {'context': context},
                                          status_code=status.HTTP_400_BAD_REQUEST)

    user = check_auth_token_api(token, "reset_password", session, use=True)
    if not user:
        return message_page(request, "Oops", "That password reset link is invalid or has expired.",
                            status.HTTP_400_BAD_REQUEST)
    set_user_password_api(user, password, session)
    return message_page(request, "Password changed", "Your password has been changed. You can now log in.")
