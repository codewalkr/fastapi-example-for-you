import uuid

import markdown
import nh3
from fastapi import APIRouter, status, Request, Depends, Form, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session

from api.auth_apis import is_user
from api.blog_apis import (get_blogpost_by_id_api, create_blogpost_api, update_blogpost_api, delete_blogpost_by_id_api,
                           add_comment_api, get_comments_by_blogpost_id_api, delete_comment_by_id_api)
from db.db import get_session_db
from db.schemas.blog_schemas import BlogPostIn, CommentIn
from web.images import save_cover_image

router = APIRouter()

templates = Jinja2Templates('web/templates')

WORDS_PER_MINUTE = 265

def read_time_minutes(text: str) -> int:
    return max(1, round(len(text.split()) / WORDS_PER_MINUTE))

@router.get('/blog/create', response_class=HTMLResponse, status_code=status.HTTP_200_OK)
def blogpost_create_get_view(*, request: Request, session: Session = Depends(get_session_db)):

    current_user = is_user(request, session)
    if current_user is None:
        return RedirectResponse(url='/auth/login', status_code=status.HTTP_303_SEE_OTHER)
    if not current_user.is_author:
        return RedirectResponse(url='/', status_code=status.HTTP_303_SEE_OTHER)

    context = {
        "page": "create",
        "user": current_user
    }

    return templates.TemplateResponse(request, 'blog_create.html', {'context': context})

@router.post('/blog/create', response_class=HTMLResponse)
def blogpost_create_post_view(*,
                              request: Request,
                              title: str = Form(...),
                              teaser: str = Form(...),
                              content: str = Form(...),
                              cover_image: UploadFile = File(...),
                              published: bool = Form(False),
                              session: Session = Depends(get_session_db)):
    current_user = is_user(request, session)
    if current_user is None:
        return RedirectResponse(url='/auth/login', status_code=status.HTTP_303_SEE_OTHER)
    if not current_user.is_author:
        return RedirectResponse(url='/', status_code=status.HTTP_303_SEE_OTHER)
    cover_image_path = save_cover_image(cover_image)
    new_blogpost = BlogPostIn(title=title, teaser=teaser, content=content,
                              cover_image=cover_image_path, published=published)
    post = create_blogpost_api(blogpost_in=new_blogpost, author_id=current_user.id, session=session)
    return RedirectResponse(f'/blog/{post.id}', status_code=status.HTTP_303_SEE_OTHER)

@router.get('/blog/update/{id}', response_class=HTMLResponse, status_code=status.HTTP_200_OK)
def blogpost_update_get_view(*, id: uuid.UUID, request: Request, session: Session = Depends(get_session_db)):

    current_user = is_user(request, session)
    if current_user is None:
        return RedirectResponse(url='/auth/login', status_code=status.HTTP_303_SEE_OTHER)
    if not current_user.is_author:
        return RedirectResponse(url='/', status_code=status.HTTP_303_SEE_OTHER)

    post = get_blogpost_by_id_api(id=id, session=session)
    if post.blogpost_author_id != current_user.id:
        return RedirectResponse(f'/blog/{id}', status_code=status.HTTP_303_SEE_OTHER)

    context = {
        "page": "blog_update",
        "post": post,
        "user": current_user
    }

    return templates.TemplateResponse(request, 'blog_update.html', {'context': context})

@router.post('/blog/update/{id}', response_class=HTMLResponse)
def blogpost_update_post_view(*,
                              id: uuid.UUID,
                              request: Request,
                              title: str = Form(...),
                              teaser: str = Form(...),
                              content: str = Form(...),
                              cover_image: UploadFile | None = File(None),
                              published: bool = Form(False),
                              session: Session = Depends(get_session_db)):
    current_user = is_user(request, session)
    if current_user is None:
        return RedirectResponse(url='/auth/login', status_code=status.HTTP_303_SEE_OTHER)
    if not current_user.is_author:
        return RedirectResponse(url='/', status_code=status.HTTP_303_SEE_OTHER)
    post = get_blogpost_by_id_api(id=id, session=session)
    if post.blogpost_author_id != current_user.id:
        return RedirectResponse(f'/blog/{id}', status_code=status.HTTP_303_SEE_OTHER)
    cover_image_path = post.cover_image
    if cover_image and cover_image.filename:
        cover_image_path = save_cover_image(cover_image)
    blogpost_updates = BlogPostIn(title=title, teaser=teaser, content=content,
                                  cover_image=cover_image_path, published=published)
    update_blogpost_api(id=id, data=blogpost_updates, session=session)
    return RedirectResponse(f'/blog/{id}', status_code=status.HTTP_303_SEE_OTHER)

@router.post('/blog/delete/{id}', response_class=HTMLResponse)
def blogpost_delete_post_view(*, id: uuid.UUID, request: Request, session: Session = Depends(get_session_db)):
    current_user = is_user(request, session)
    if current_user is None:
        return RedirectResponse(url='/auth/login', status_code=status.HTTP_303_SEE_OTHER)
    if not current_user.is_author:
        return RedirectResponse(url='/', status_code=status.HTTP_303_SEE_OTHER)
    post = get_blogpost_by_id_api(id=id, session=session)
    if post.blogpost_author_id != current_user.id:
        return RedirectResponse(f'/blog/{id}', status_code=status.HTTP_303_SEE_OTHER)
    delete_blogpost_by_id_api(id=id, session=session)
    return RedirectResponse('/', status_code=status.HTTP_303_SEE_OTHER)

@router.get('/blog/{id}', response_class=HTMLResponse, status_code=status.HTTP_200_OK)
def blogpost_get_view(*, id: uuid.UUID, request: Request, session: Session = Depends(get_session_db)):

    current_user = is_user(request, session)
    post = get_blogpost_by_id_api(id=id, session=session)
    comments = get_comments_by_blogpost_id_api(blogpost_id=id, session=session)
    blogpost_owner = current_user is not None and post.blogpost_author_id == current_user.id
    markdown_content = nh3.clean(markdown.markdown(post.content))

    context = {
        "page": "blog",
        "post": post,
        "markdown": markdown_content,
        "blogpost_readtime": read_time_minutes(post.content),
        "user": current_user,
        "blogpost_owner": blogpost_owner,
        "comments": comments,
    }

    return templates.TemplateResponse(request, 'blogpost.html', {'context': context})

@router.post('/blog/{id}/comment', response_class=HTMLResponse)
def comment_create_post_view(*,
                             id: uuid.UUID,
                             request: Request,
                             comment: str = Form(...),
                             session: Session = Depends(get_session_db)):
    current_user = is_user(request, session)
    if current_user is None:
        return RedirectResponse(url='/auth/login', status_code=status.HTTP_303_SEE_OTHER)
    add_comment_api(blogpost_id=id, user_id=current_user.id, comment_input=CommentIn(comment=comment), session=session)
    return RedirectResponse(f'/blog/{id}', status_code=status.HTTP_303_SEE_OTHER)

@router.post('/blog/{id}/comment/{comment_id}/delete', response_class=HTMLResponse)
def comment_delete_post_view(*,
                             id: uuid.UUID,
                             comment_id: uuid.UUID,
                             request: Request,
                             session: Session = Depends(get_session_db)):
    current_user = is_user(request, session)
    if current_user is None:
        return RedirectResponse(url='/auth/login', status_code=status.HTTP_303_SEE_OTHER)
    delete_comment_by_id_api(comment_id=comment_id, comment_author_id=current_user.id, session=session)
    return RedirectResponse(f'/blog/{id}', status_code=status.HTTP_303_SEE_OTHER)
