import uuid

from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session

from api.admin_apis import (delete_any_comment_api, delete_user_by_id_api, get_all_blogposts_api,
                            get_all_comments_api, get_all_users_api, get_site_counts_api,
                            update_blogpost_published_api, update_comment_approval_api, update_user_api)
from api.auth_apis import is_user
from api.blog_apis import delete_blogpost_by_id_api
from db.db import get_session_db
from db.schemas.user_schemas import User, UserUpdate

router = APIRouter()

templates = Jinja2Templates('web/templates')

def get_superuser(request: Request, session: Session) -> User | None:
    """The logged-in user if they're a superuser, otherwise None."""
    current_user = is_user(request, session)
    if current_user is None or not current_user.is_superuser:
        return None
    return current_user

def not_allowed() -> RedirectResponse:
    return RedirectResponse(url='/', status_code=status.HTTP_303_SEE_OTHER)

# Dashboard
@router.get('/admin', response_class=HTMLResponse, status_code=status.HTTP_200_OK)
def admin_view(*, request: Request, session: Session = Depends(get_session_db)):
    current_user = get_superuser(request, session)
    if current_user is None:
        return not_allowed()

    context = {
        "page": "admin",
        "user": current_user,
        "counts": get_site_counts_api(session),
    }

    return templates.TemplateResponse(request, 'admin/admin.html', {'context': context})

# Users
@router.get('/admin/users', response_class=HTMLResponse, status_code=status.HTTP_200_OK)
def admin_users_view(*, request: Request, session: Session = Depends(get_session_db)):
    current_user = get_superuser(request, session)
    if current_user is None:
        return not_allowed()

    context = {
        "page": "users",
        "user": current_user,
        "users": get_all_users_api(session=session),
    }

    return templates.TemplateResponse(request, 'admin/users.html', {'context': context})

@router.post('/admin/users/{id}/update', response_class=HTMLResponse)
def admin_user_update_view(*,
                           id: uuid.UUID,
                           request: Request,
                           is_superuser: bool = Form(False),
                           is_active: bool = Form(False),
                           is_author: bool = Form(False),
                           is_member: bool = Form(False),
                           session: Session = Depends(get_session_db)):
    current_user = get_superuser(request, session)
    if current_user is None:
        return not_allowed()
    # Stop administrators locking themselves out
    if id == current_user.id:
        is_superuser, is_active = True, True

    user_updates = UserUpdate(is_superuser=is_superuser, is_active=is_active,
                              is_author=is_author, is_member=is_member)
    update_user_api(id=id, data=user_updates, session=session)
    return RedirectResponse('/admin/users', status_code=status.HTTP_303_SEE_OTHER)

@router.post('/admin/users/{id}/delete', response_class=HTMLResponse)
def admin_user_delete_view(*, id: uuid.UUID, request: Request, session: Session = Depends(get_session_db)):
    current_user = get_superuser(request, session)
    if current_user is None:
        return not_allowed()
    if id != current_user.id:
        delete_user_by_id_api(id=id, session=session)
    return RedirectResponse('/admin/users', status_code=status.HTTP_303_SEE_OTHER)

# Comments
@router.get('/admin/comments', response_class=HTMLResponse, status_code=status.HTTP_200_OK)
def admin_comments_view(*, request: Request, session: Session = Depends(get_session_db)):
    current_user = get_superuser(request, session)
    if current_user is None:
        return not_allowed()

    context = {
        "page": "comments",
        "user": current_user,
        "comments": get_all_comments_api(session=session),
    }

    return templates.TemplateResponse(request, 'admin/comments.html', {'context': context})

@router.post('/admin/comments/{id}/update', response_class=HTMLResponse)
def admin_comment_update_view(*,
                              id: uuid.UUID,
                              request: Request,
                              approved: bool = Form(False),
                              session: Session = Depends(get_session_db)):
    if get_superuser(request, session) is None:
        return not_allowed()
    update_comment_approval_api(id=id, approved=approved, session=session)
    return RedirectResponse('/admin/comments', status_code=status.HTTP_303_SEE_OTHER)

@router.post('/admin/comments/{id}/delete', response_class=HTMLResponse)
def admin_comment_delete_view(*, id: uuid.UUID, request: Request, session: Session = Depends(get_session_db)):
    if get_superuser(request, session) is None:
        return not_allowed()
    delete_any_comment_api(id=id, session=session)
    return RedirectResponse('/admin/comments', status_code=status.HTTP_303_SEE_OTHER)

# Blog posts
@router.get('/admin/blogposts', response_class=HTMLResponse, status_code=status.HTTP_200_OK)
def admin_blogposts_view(*, request: Request, session: Session = Depends(get_session_db)):
    current_user = get_superuser(request, session)
    if current_user is None:
        return not_allowed()

    context = {
        "page": "blogposts",
        "user": current_user,
        "blogposts": get_all_blogposts_api(session=session),
    }

    return templates.TemplateResponse(request, 'admin/blogposts.html', {'context': context})

@router.post('/admin/blogposts/{id}/update', response_class=HTMLResponse)
def admin_blogpost_update_view(*,
                               id: uuid.UUID,
                               request: Request,
                               published: bool = Form(False),
                               session: Session = Depends(get_session_db)):
    if get_superuser(request, session) is None:
        return not_allowed()
    update_blogpost_published_api(id=id, published=published, session=session)
    return RedirectResponse('/admin/blogposts', status_code=status.HTTP_303_SEE_OTHER)

@router.post('/admin/blogposts/{id}/delete', response_class=HTMLResponse)
def admin_blogpost_delete_view(*, id: uuid.UUID, request: Request, session: Session = Depends(get_session_db)):
    if get_superuser(request, session) is None:
        return not_allowed()
    delete_blogpost_by_id_api(id=id, session=session)
    return RedirectResponse('/admin/blogposts', status_code=status.HTTP_303_SEE_OTHER)
