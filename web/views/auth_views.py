from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session

from api.auth_apis import AUTH_COOKIE, authenticate_user_api, create_access_token_api, is_user, set_auth_cookie
from db.db import get_session_db

router = APIRouter()

templates = Jinja2Templates('web/templates')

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
        context = {
            "page": "login",
            "username": username,
            "msg": "Incorrect username or password"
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
