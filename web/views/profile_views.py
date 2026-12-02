from fastapi import APIRouter, Depends, File, Form, Request, UploadFile, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session

from api.auth_apis import is_user, set_user_password_api, update_user_profile_api, verify_password_api
from db.db import get_session_db
from db.schemas.user_schemas import User, UserProfileIn
from web.images import save_profile_image
from web.views.auth_views import MIN_PASSWORD_LENGTH

router = APIRouter()

templates = Jinja2Templates('web/templates')

def profile_page(request: Request, user: User, message: str | None = None, error: str | None = None,
                 status_code: int = status.HTTP_200_OK):
    context = {
        "page": "profile",
        "user": user,
        "message": message,
        "error": error,
    }
    return templates.TemplateResponse(request, 'profile/profile.html', {'context': context}, status_code=status_code)

@router.get('/profile', response_class=HTMLResponse, status_code=status.HTTP_200_OK)
def profile_view(*, request: Request, session: Session = Depends(get_session_db)):
    current_user = is_user(request, session)
    if current_user is None:
        return RedirectResponse(url='/auth/login', status_code=status.HTTP_303_SEE_OTHER)
    return profile_page(request, current_user)

@router.post('/profile', response_class=HTMLResponse)
def profile_update_view(*,
                        request: Request,
                        first_name: str = Form(...),
                        last_name: str = Form(...),
                        profile_image: UploadFile | None = File(None),
                        session: Session = Depends(get_session_db)):
    current_user = is_user(request, session)
    if current_user is None:
        return RedirectResponse(url='/auth/login', status_code=status.HTTP_303_SEE_OTHER)

    profile_image_path = current_user.profile_image
    if profile_image and profile_image.filename:
        profile_image_path = save_profile_image(profile_image)
    user_updates = UserProfileIn(first_name=first_name, last_name=last_name, profile_image=profile_image_path)
    # Always the logged-in user: never an id sent by the browser
    update_user_profile_api(id=current_user.id, data=user_updates, session=session)
    return profile_page(request, current_user, message="Your details have been updated.")

@router.post('/profile/password', response_class=HTMLResponse)
def profile_password_view(*,
                          request: Request,
                          current_password: str = Form(...),
                          new_password: str = Form(...),
                          session: Session = Depends(get_session_db)):
    current_user = is_user(request, session)
    if current_user is None:
        return RedirectResponse(url='/auth/login', status_code=status.HTTP_303_SEE_OTHER)

    # Ask for the current password, so someone using an unattended, logged-in
    # browser can't lock the owner out of their account
    if not verify_password_api(current_password, current_user.hashed_password):
        return profile_page(request, current_user, error="Your current password wasn't right.",
                            status_code=status.HTTP_400_BAD_REQUEST)
    if len(new_password) < MIN_PASSWORD_LENGTH:
        return profile_page(request, current_user,
                            error=f"Please choose a password of at least {MIN_PASSWORD_LENGTH} characters.",
                            status_code=status.HTTP_400_BAD_REQUEST)

    set_user_password_api(current_user, new_password, session)
    return profile_page(request, current_user, message="Your password has been changed.")
