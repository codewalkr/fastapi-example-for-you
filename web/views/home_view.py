from fastapi import APIRouter, status, Request, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from prometheus_client import Counter
from sqlmodel import Session

from api.auth_apis import is_user
from api.blog_apis import get_blogposts_api
from db.db import get_session_db

router = APIRouter()

templates = Jinja2Templates('web/templates')

HOME_PAGE_HITS = Counter('home_page_hits', 'Number of times the home page has been viewed')

@router.get('/', response_class=HTMLResponse, status_code=status.HTTP_200_OK)
def home_view(*, request: Request, session: Session = Depends(get_session_db)):

    HOME_PAGE_HITS.inc()
    blogposts = get_blogposts_api(limit=3, session=session)
    current_user = is_user(request, session)

    context = {
        "page": "home",
        "blogposts": blogposts,
        "user": current_user
    }

    return templates.TemplateResponse(request, 'home.html', {'context': context})
