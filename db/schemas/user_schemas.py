import uuid
import datetime

from pydantic import ConfigDict, EmailStr
from sqlmodel import SQLModel, Field, Relationship

from db.schemas.blog_schemas import BlogPost, BlogPostOut, Comment, CommentOut

class UserIn(SQLModel):
    first_name: str
    last_name: str
    email: EmailStr
    username: EmailStr
    profile_image: str
    is_superuser: bool = False
    is_active: bool = True
    is_author: bool = False
    is_member: bool = False
    password: str = Field(min_length=8)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "first_name": "John",
                "last_name": "Smith",
                "email": "jsmith@email.com",
                "username": "jsmith@email.com",
                "profile_image": "/static/img/default_profile.png",
                "is_superuser": True,
                "is_active": True,
                "is_author": True,
                "is_member": False,
                "password": "changeme",
            }
        }
    )

class UserOut(SQLModel):
    id: uuid.UUID
    first_name: str
    last_name: str
    email: EmailStr
    username: EmailStr
    profile_image: str
    is_superuser: bool
    is_active: bool
    is_author: bool
    is_member: bool
    created_date: datetime.datetime
    blogposts: list[BlogPostOut] = []
    comments: list[CommentOut] = []

# What users can change about themselves
class UserProfileIn(SQLModel):
    first_name: str = Field(min_length=1)
    last_name: str = Field(min_length=1)
    profile_image: str

# For site administrators changing what a user can do
class UserUpdate(SQLModel):
    is_superuser: bool
    is_active: bool
    is_author: bool
    is_member: bool

# SQLModel Database Schemas
class User(SQLModel, table=True):
    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True)
    first_name: str
    last_name: str
    email: EmailStr = Field(unique=True, index=True)
    username: EmailStr = Field(unique=True, index=True)
    profile_image: str
    is_superuser: bool = False
    is_active: bool = True
    is_author: bool = False
    is_member: bool = False
    hashed_password: str
    created_date: datetime.datetime = Field(
        default_factory=lambda: datetime.datetime.now(datetime.UTC))
    blogposts: list[BlogPost] = Relationship(back_populates="blogpost_author")
    comments: list[Comment] = Relationship(back_populates="comment_author")

# Single-use tokens for email verification and password reset links
class AuthToken(SQLModel, table=True):
    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True)
    token_hash: str = Field(unique=True, index=True)
    purpose: str  # "verify_email" or "reset_password"
    user_id: uuid.UUID = Field(foreign_key="user.id", ondelete="CASCADE")
    expires: datetime.datetime
