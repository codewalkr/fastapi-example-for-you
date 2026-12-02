import uuid

from fastapi import Depends, status, APIRouter, HTTPException
from sqlmodel import Session, select

from db.schemas.blog_schemas import BlogPostIn, BlogPostOut, BlogPost, CommentIn, CommentOut, Comment
from db.db import get_session_db

router = APIRouter()

@router.post('/blog/create', status_code=status.HTTP_201_CREATED)
def create_blogpost_api(blogpost_in: BlogPostIn, author_id: uuid.UUID | None = None,
                        session: Session = Depends(get_session_db)) -> BlogPostOut:
    new_blogpost = BlogPost.model_validate(blogpost_in, update={"blogpost_author_id": author_id})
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

# Comments
@router.post('/blog/{blogpost_id}/comment', status_code=status.HTTP_201_CREATED)
def add_comment_api(blogpost_id: uuid.UUID, user_id: uuid.UUID, comment_input: CommentIn,
                    session: Session = Depends(get_session_db)) -> CommentOut:
    if not session.get(BlogPost, blogpost_id):
        raise HTTPException(status_code=404, detail=f"No blog post found with id {blogpost_id}.")
    new_comment = Comment.model_validate(comment_input, update={"blogpost_id": blogpost_id,
                                                                "comment_author_id": user_id})
    session.add(new_comment)
    session.commit()
    session.refresh(new_comment)
    return new_comment

@router.get('/blog/{blogpost_id}/comments', status_code=status.HTTP_200_OK)
def get_comments_by_blogpost_id_api(blogpost_id: uuid.UUID, approved_only: bool = True,
                                    session: Session = Depends(get_session_db)) -> list[CommentOut]:
    query = select(Comment).where(Comment.blogpost_id == blogpost_id)
    if approved_only:
        query = query.where(Comment.approved == True)
    return session.exec(query.order_by(Comment.created_date.desc())).all()

@router.delete('/blog/comment/{comment_id}', status_code=status.HTTP_204_NO_CONTENT)
def delete_comment_by_id_api(comment_id: uuid.UUID, comment_author_id: uuid.UUID,
                             session: Session = Depends(get_session_db)) -> None:
    comment = session.get(Comment, comment_id)
    if not comment or comment.comment_author_id != comment_author_id:
        raise HTTPException(status_code=404,
                            detail=f"No comment found with id {comment_id}, or it isn't yours to delete.")
    session.delete(comment)
    session.commit()
