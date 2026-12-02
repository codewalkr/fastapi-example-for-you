import uuid

from fastapi import Depends, status, APIRouter, HTTPException
from sqlmodel import Session, select

from db.schemas.blog_schemas import BlogPostIn, BlogPostOut, BlogPost
from db.db import get_session_db

router = APIRouter()

@router.post('/blog/create', status_code=status.HTTP_201_CREATED)
def create_blogpost_api(blogpost_in: BlogPostIn, session: Session = Depends(get_session_db)) -> BlogPostOut:
    new_blogpost = BlogPost.model_validate(blogpost_in)
    session.add(new_blogpost)
    session.commit()
    session.refresh(new_blogpost)
    return new_blogpost

@router.get('/blog', status_code=status.HTTP_200_OK)
def get_blogposts_api(limit: int | None = None, session: Session = Depends(get_session_db)) -> list[BlogPostOut]:
    query = (select(BlogPost)
             .where(BlogPost.published == True)
             .order_by(BlogPost.created_date.desc())
             .limit(limit))
    return session.exec(query).all()

@router.get('/blog/{id}', status_code=status.HTTP_200_OK)
def get_blogpost_by_id_api(id: uuid.UUID, session: Session = Depends(get_session_db)) -> BlogPostOut:
    post = session.get(BlogPost, id)
    if not post:
        raise HTTPException(status_code=404, detail=f"No blog post found with id {id}.")
    return post

@router.put('/blog/{id}', status_code=status.HTTP_200_OK)
def update_blogpost_api(id: uuid.UUID, data: BlogPostIn, session: Session = Depends(get_session_db)) -> BlogPostOut:
    post = session.get(BlogPost, id)
    if not post:
        raise HTTPException(status_code=404, detail=f"No blog post found with id {id}.")
    post.sqlmodel_update(data.model_dump())
    session.add(post)
    session.commit()
    session.refresh(post)
    return post

@router.delete('/blog/{id}', status_code=status.HTTP_204_NO_CONTENT)
def delete_blogpost_by_id_api(id: uuid.UUID, session: Session = Depends(get_session_db)) -> None:
    post = session.get(BlogPost, id)
    if not post:
        raise HTTPException(status_code=404, detail=f"No blog post found with id {id}.")
    session.delete(post)
    session.commit()
