import uuid
import datetime

from pydantic import ConfigDict
from sqlmodel import SQLModel, Field

# Posts Schemas
class BlogPostIn(SQLModel):
    title: str
    teaser: str  # NEW
    content: str
    cover_image: str
    published: bool

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "Lorem ipsum",
                "teaser": "Lorem ipsum dolor sit amet, consectetur adipiscing elit.",  # NEW
                "content": "Lorem ipsum dolor sit amet, consectetur adipiscing elit, sed do eiusmod tempor incididunt ut labore et dolore magna aliqua. Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris nisi ut aliquip ex ea commodo consequat. Duis aute irure dolor in reprehenderit in voluptate velit esse cillum dolore eu fugiat nulla pariatur. Excepteur sint occaecat cupidatat non proident, sunt in culpa qui officia deserunt mollit anim id est laborum.",
                "cover_image": "http://www.exampleforyou.net/static/img/excepteur_sint.jpg",
                "published": True
            }
        }
    )

class BlogPostOut(BlogPostIn):
    id: uuid.UUID
    created_date: datetime.datetime

# SQLModel Database Schemas
class BlogPost(BlogPostIn, table=True):
    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True)
    created_date: datetime.datetime = Field(
        default_factory=lambda: datetime.datetime.now(datetime.UTC))
