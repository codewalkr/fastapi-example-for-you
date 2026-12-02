import datetime
import secrets
import string
import uuid

from captcha.image import ImageCaptcha
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlmodel import Session, delete

from db.db import get_session_db
from db.schemas.captcha_schemas import Captcha

router = APIRouter()

CAPTCHA_LENGTH = 5
CAPTCHA_LIFETIME = datetime.timedelta(minutes=10)
# No 0/o or 1/l/i: they're too easy to confuse in a distorted image
CAPTCHA_ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"

# Functions
def create_captcha(session: Session) -> Captcha:
    """Create and store a new CAPTCHA, removing any that have expired."""
    expired_before = datetime.datetime.now(datetime.UTC) - CAPTCHA_LIFETIME
    session.exec(delete(Captcha).where(Captcha.created < expired_before))
    text = ''.join(secrets.choice(CAPTCHA_ALPHABET) for _ in range(CAPTCHA_LENGTH))
    captcha = Captcha(text=text)
    session.add(captcha)
    session.commit()
    session.refresh(captcha)
    return captcha

def verify_captcha(id: uuid.UUID, text: str, session: Session) -> bool:
    """Check an answer. Each CAPTCHA can only be tried once, right or wrong."""
    captcha = session.get(Captcha, id)
    if not captcha:
        return False
    session.delete(captcha)
    session.commit()
    not_expired = datetime.datetime.now(datetime.UTC) - captcha.created < CAPTCHA_LIFETIME
    return not_expired and secrets.compare_digest(captcha.text, text.strip().lower())

# Routes
@router.get('/captcha/{id}.png', include_in_schema=False)
def captcha_image(id: uuid.UUID, session: Session = Depends(get_session_db)) -> Response:
    captcha = session.get(Captcha, id)
    if not captcha:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    image = ImageCaptcha(width=280, height=90).generate(captcha.text)
    return Response(content=image.getvalue(), media_type="image/png",
                    headers={"Cache-Control": "no-store"})
