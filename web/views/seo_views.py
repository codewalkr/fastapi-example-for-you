from fastapi import APIRouter, Depends
from fastapi.responses import PlainTextResponse, Response
from sqlmodel import Session

from api.blog_apis import get_blogposts_api
from config.settings import settings
from db.db import get_session_db

router = APIRouter()

@router.get('/robots.txt', response_class=PlainTextResponse, include_in_schema=False)
def robots_txt():
    return (
        "User-agent: *\n"
        "Disallow: /admin\n"
        "Disallow: /profile\n"
        "Disallow: /auth/\n"
        "Disallow: /member\n"
        f"Sitemap: {settings.CONF_MAIN_DOMAIN}/sitemap.xml\n"
    )

@router.get('/sitemap.xml', include_in_schema=False)
def sitemap_xml(session: Session = Depends(get_session_db)):
    domain = settings.CONF_MAIN_DOMAIN
    urls = [f"  <url><loc>{domain}/</loc></url>",
            f"  <url><loc>{domain}/contact</loc></url>"]
    for post in get_blogposts_api(session=session):
        urls.append(f"  <url><loc>{domain}/blog/{post.id}</loc>"
                    f"<lastmod>{post.created_date.date().isoformat()}</lastmod></url>")
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
           + "\n".join(urls) + "\n</urlset>\n")
    return Response(content=xml, media_type="application/xml")
