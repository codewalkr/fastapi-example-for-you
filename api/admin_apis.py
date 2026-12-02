import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, delete, func, select

from db.db import get_session_db
from db.schemas.blog_schemas import BlogPost, BlogPostOut, Comment, CommentOut
from db.schemas.user_schemas import AuthToken, User, UserOut, UserUpdate

router = APIRouter()

# Dashboard
def get_site_counts_api(session: Session) -> dict[str, int]:
    def count(query) -> int:
        return session.exec(query).one()
    return {
        "users": count(select(func.count()).select_from(User)),
        "blogposts": count(select(func.count()).select_from(BlogPost)),
        "comments": count(select(func.count()).select_from(Comment)),
        "comments_pending": count(select(func.count()).select_from(Comment).where(Comment.approved == False)),
    }

# Users
@router.get('/admin/users', status_code=status.HTTP_200_OK)
def get_all_users_api(session: Session = Depends(get_session_db)) -> list[UserOut]:
    return session.exec(select(User).order_by(User.created_date.desc())).all()

@router.put('/admin/users/{id}', status_code=status.HTTP_200_OK)
def update_user_api(id: uuid.UUID, data: UserUpdate, session: Session = Depends(get_session_db)) -> UserOut:
    user = session.get(User, id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No user found with id {id}.")
    user.sqlmodel_update(data.model_dump())
    session.add(user)
    session.commit()
    session.refresh(user)
    return user

@router.delete('/admin/users/{id}', status_code=status.HTTP_204_NO_CONTENT)
def delete_user_by_id_api(id: uuid.UUID, session: Session = Depends(get_session_db)) -> None:
    user = session.get(User, id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No user found with id {id}.")
    # Their posts and comments stay, without an author (SQLAlchemy sets the
    # foreign keys to NULL); their email and password reset links go
    session.exec(delete(AuthToken).where(AuthToken.user_id == id))
    session.delete(user)
    session.commit()

# Comments
@router.get('/admin/comments', status_code=status.HTTP_200_OK)
def get_all_comments_api(session: Session = Depends(get_session_db)) -> list[CommentOut]:
    return session.exec(select(Comment).order_by(Comment.created_date.desc())).all()

@router.put('/admin/comments/{id}', status_code=status.HTTP_200_OK)
def update_comment_approval_api(id: uuid.UUID, approved: bool, session: Session = Depends(get_session_db)) -> CommentOut:
    comment = session.get(Comment, id)
    if not comment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No comment found with id {id}.")
    comment.approved = approved
    session.add(comment)
    session.commit()
    session.refresh(comment)
    return comment

@router.delete('/admin/comments/{id}', status_code=status.HTTP_204_NO_CONTENT)
def delete_any_comment_api(id: uuid.UUID, session: Session = Depends(get_session_db)) -> None:
    comment = session.get(Comment, id)
    if not comment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No comment found with id {id}.")
    session.delete(comment)
    session.commit()

# Blog posts
@router.get('/admin/blogposts', status_code=status.HTTP_200_OK)
def get_all_blogposts_api(session: Session = Depends(get_session_db)) -> list[BlogPostOut]:
    return session.exec(select(BlogPost).order_by(BlogPost.created_date.desc())).all()

@router.put('/admin/blogposts/{id}', status_code=status.HTTP_200_OK)
def update_blogpost_published_api(id: uuid.UUID, published: bool,
                                  session: Session = Depends(get_session_db)) -> BlogPostOut:
    post = session.get(BlogPost, id)
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No blog post found with id {id}.")
    post.published = published
    session.add(post)
    session.commit()
    session.refresh(post)
    return post
