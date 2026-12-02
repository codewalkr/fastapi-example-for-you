import uuid
import datetime
from typing import TYPE_CHECKING

from pydantic import ConfigDict
from sqlmodel import SQLModel, Field, Relationship

if TYPE_CHECKING:
    from db.schemas.user_schemas import User

# Comment Schemas
class CommentIn(SQLModel):
    comment: str = Field(min_length=1, max_length=2000)

class CommentOut(CommentIn):
    id: uuid.UUID
    approved: bool
    created_date: datetime.datetime
    comment_author_id: uuid.UUID | None

# Posts Schemas
class BlogPostIn(SQLModel):
    title: str
    teaser: str
    content: str
    cover_image: str
    published: bool

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "Lorem ipsum",
                "teaser": "Lorem ipsum dolor sit amet, consectetur adipiscing elit.",
                "content": "Lorem ipsum dolor sit amet, consectetur adipiscing elit, sed do eiusmod tempor incididunt ut labore et dolore magna aliqua. Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris nisi ut aliquip ex ea commodo consequat. Duis aute irure dolor in reprehenderit in voluptate velit esse cillum dolore eu fugiat nulla pariatur. Excepteur sint occaecat cupidatat non proident, sunt in culpa qui officia deserunt mollit anim id est laborum.",
                "cover_image": "http://www.exampleforyou.net/static/img/excepteur_sint.jpg",
                "published": True
            }
        }
    )

class BlogPostOut(BlogPostIn):
    id: uuid.UUID
    created_date: datetime.datetime
    blogpost_author_id: uuid.UUID | None
    comments: list[CommentOut] = []

# SQLModel Database Schemas
class BlogPost(BlogPostIn, table=True):
    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True)
    created_date: datetime.datetime = Field(
        default_factory=lambda: datetime.datetime.now(datetime.UTC))
    blogpost_author_id: uuid.UUID | None = Field(default=None, foreign_key="user.id")
    blogpost_author: "User" = Relationship(back_populates="blogposts")
    comments: list["Comment"] = Relationship(back_populates="blogpost", cascade_delete=True)

class Comment(CommentIn, table=True):
    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True)
    created_date: datetime.datetime = Field(
        default_factory=lambda: datetime.datetime.now(datetime.UTC))
    approved: bool = False
    blogpost_id: uuid.UUID = Field(foreign_key="blogpost.id", ondelete="CASCADE")
    blogpost: BlogPost = Relationship(back_populates="comments")
    comment_author_id: uuid.UUID | None = Field(default=None, foreign_key="user.id")
    comment_author: "User" = Relationship(back_populates="comments")
