import uuid
import datetime

from sqlmodel import SQLModel, Field

class Captcha(SQLModel, table=True):
    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True)
    text: str = Field(max_length=10)
    created: datetime.datetime = Field(
        default_factory=lambda: datetime.datetime.now(datetime.UTC))
