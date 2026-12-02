import datetime
import hashlib
import secrets
import uuid
from typing import Annotated

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash
from pydantic import BaseModel
from sqlmodel import Session, delete, select

from config.settings import settings
from db.db import get_session_db
from db.schemas.user_schemas import AuthToken, User, UserIn, UserOut, UserProfileIn

router = APIRouter()

AUTH_COOKIE = "access_token"

password_hash = PasswordHash.recommended()
DUMMY_HASH = password_hash.hash("dummypassword")

class Token(BaseModel):
    access_token: str
    token_type: str

# Functions
def get_password_hash_api(password: str) -> str:
    return password_hash.hash(password)

def verify_password_api(plain_password: str, hashed_password: str) -> bool:
    return password_hash.verify(plain_password, hashed_password)

def authenticate_user_api(username: str, password: str, session: Session) -> User | None:
    query = select(User).where(User.username == username)
    user = session.exec(query).first()
    if not user:
        # Check against a dummy hash anyway, so the response takes the same time
        # whether or not the user exists (otherwise timing reveals valid usernames)
        verify_password_api(password, DUMMY_HASH)
        return None
    if not verify_password_api(password, user.hashed_password):
        return None
    return user

def create_access_token_api(user_id: uuid.UUID) -> str:
    now = datetime.datetime.now(datetime.UTC)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + datetime.timedelta(minutes=settings.CONF_AUTH_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, settings.CONF_AUTH_SECRET_KEY, algorithm=settings.CONF_AUTH_ALGORITHM)

def set_auth_cookie(response: Response, token: str) -> None:
    response.set_cookie(key=AUTH_COOKIE,
                        value=token,
                        max_age=settings.CONF_AUTH_EXPIRE_MINUTES * 60,
                        httponly=True,
                        secure=settings.CONF_AUTH_COOKIE_SECURE,
                        samesite="lax")

def get_current_user_api(request: Request) -> uuid.UUID | None:
    """The id of the logged-in user, from the JWT in the cookie, or None."""
    token = request.cookies.get(AUTH_COOKIE)
    if token is None:
        return None
    try:
        payload = jwt.decode(token, settings.CONF_AUTH_SECRET_KEY, algorithms=[settings.CONF_AUTH_ALGORITHM])
        return uuid.UUID(payload["sub"])
    except (InvalidTokenError, KeyError, ValueError):
        # Expired, tampered with or malformed: treat the visitor as logged out
        return None

def is_user(request: Request, session: Session) -> User | None:
    """The logged-in, active user, or None."""
    user_id = get_current_user_api(request)
    if user_id is None:
        return None
    user = session.get(User, user_id)
    if not user or not user.is_active:
        return None
    return user

def get_user_by_email_api(email: str, session: Session) -> User | None:
    return session.exec(select(User).where(User.email == email)).first()

def set_user_password_api(user: User, password: str, session: Session) -> None:
    user.hashed_password = get_password_hash_api(password)
    session.add(user)
    session.commit()

# Single-use tokens for links sent by email
def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()

def create_auth_token_api(user_id: uuid.UUID, purpose: str, lifetime: datetime.timedelta,
                          session: Session) -> str:
    """Create a token for a link, replacing any earlier one. Returns the token itself;
    only its hash is stored, so the database alone can't be used to follow the link."""
    now = datetime.datetime.now(datetime.UTC)
    session.exec(delete(AuthToken).where(AuthToken.expires < now))
    session.exec(delete(AuthToken).where(AuthToken.user_id == user_id, AuthToken.purpose == purpose))
    token = secrets.token_urlsafe(32)
    session.add(AuthToken(token_hash=hash_token(token), purpose=purpose, user_id=user_id, expires=now + lifetime))
    session.commit()
    return token

def check_auth_token_api(token: str, purpose: str, session: Session, use: bool = False) -> User | None:
    """The user a valid, unexpired token belongs to, or None. With use=True the token is deleted."""
    query = select(AuthToken).where(AuthToken.token_hash == hash_token(token), AuthToken.purpose == purpose)
    auth_token = session.exec(query).first()
    if not auth_token or auth_token.expires < datetime.datetime.now(datetime.UTC):
        return None
    user = session.get(User, auth_token.user_id)
    if use:
        session.delete(auth_token)
        session.commit()
    return user

# APIs
@router.post('/auth/create/user', status_code=status.HTTP_201_CREATED)
def create_user_api(user_in: UserIn, session: Session = Depends(get_session_db)) -> UserOut:
    if session.exec(select(User).where(User.email == user_in.email)).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A user with that email already exists.")
    new_user = User.model_validate(user_in, update={"hashed_password": get_password_hash_api(user_in.password)})
    session.add(new_user)
    session.commit()
    session.refresh(new_user)
    return new_user

@router.get('/auth/user/{id}', status_code=status.HTTP_200_OK)
def get_user_by_id_api(id: uuid.UUID, session: Session = Depends(get_session_db)) -> UserOut:
    user = session.get(User, id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No user found with id {id}.")
    return user

@router.post('/auth/token')
def login_for_token_api(form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
                        session: Session = Depends(get_session_db)) -> Token:
    user = authenticate_user_api(form_data.username, form_data.password, session)
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Incorrect username or password",
                            headers={"WWW-Authenticate": "Bearer"})
    return Token(access_token=create_access_token_api(user.id), token_type="bearer")

@router.put('/auth/user/{id}/profile', status_code=status.HTTP_200_OK)
def update_user_profile_api(id: uuid.UUID, data: UserProfileIn, session: Session = Depends(get_session_db)) -> UserOut:
    user = session.get(User, id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No user found with id {id}.")
    user.sqlmodel_update(data.model_dump())
    session.add(user)
    session.commit()
    session.refresh(user)
    return user
