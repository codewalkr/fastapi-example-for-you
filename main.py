import time

import uvicorn
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.responses import PlainTextResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from prometheus_fastapi_instrumentator import Instrumentator
from starlette.exceptions import HTTPException as StarletteHTTPException

from api import health_api, blog_apis, captcha_apis, auth_apis, admin_apis, payment_apis
from config.settings import settings
from web.views import home_view, blog_views, contact_view, auth_views, admin_views, profile_views, member_views, seo_views

# Swagger UI and the OpenAPI schema are only published when the APIs are enabled
main_app = FastAPI(openapi_url="/openapi.json" if settings.CONF_ENABLE_APIS else None)

templates = Jinja2Templates('web/templates')

# CORS
origins = [
    "http://localhost:8000",
    "https://localhost:8000",
    "https://www.exampleforyou.net:8000",
    "https://www.exampleforyou.net",
]

main_app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Process-Time", "X-Health-Check"],
)

# Middleware
@main_app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.perf_counter()
    response = await call_next(request)
    process_time = time.perf_counter() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response

# CSRF defence in depth: refuse state-changing requests sent from another website
UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}

@main_app.middleware("http")
async def check_request_origin(request: Request, call_next):
    if request.method in UNSAFE_METHODS:
        origin = request.headers.get("origin")
        cross_site = request.headers.get("sec-fetch-site") == "cross-site"
        wrong_origin = origin is not None and urlsplit(origin).netloc != request.headers.get("host")
        if cross_site or wrong_origin:
            return PlainTextResponse("Cross-site request refused", status_code=403)
    return await call_next(request)

# Custom 404 page for the website; APIs keep their JSON errors
@main_app.exception_handler(StarletteHTTPException)
async def custom_http_exception_handler(request: Request, exc: StarletteHTTPException):
    if exc.status_code != 404 or request.url.path.startswith(settings.CONF_API_V1_STR):
        return await http_exception_handler(request, exc)
    return templates.TemplateResponse(request, "404.html", {"context": {"page": "404"}}, status_code=404)

def configure():
    prometheus_metrics()
    configure_routing()

def prometheus_metrics():
    # Request counts and durations for every route, published at /metrics
    Instrumentator(excluded_handlers=["/metrics"]).instrument(main_app).expose(
        main_app, include_in_schema=False, should_gzip=True)

def configure_routing():
    main_app.mount('/static', StaticFiles(directory='web/static'), name='static')
    main_app.mount(settings.CONF_IMAGE_UPLOADS_CONTEXT_PATH.rstrip('/'),
                   StaticFiles(directory=settings.CONF_IMAGE_UPLOADS_FILE_PATH, check_dir=False),
                   name='uploads')
    main_app.include_router(health_api.router, prefix=settings.CONF_API_V1_STR, tags=["health"])
    if settings.CONF_ENABLE_APIS:
        main_app.include_router(blog_apis.router, prefix=settings.CONF_API_V1_STR, tags=["blog_apis"])
        main_app.include_router(auth_apis.router, prefix=settings.CONF_API_V1_STR, tags=["auth_apis"])
        main_app.include_router(admin_apis.router, prefix=settings.CONF_API_V1_STR, tags=["admin_apis"])
    main_app.include_router(home_view.router, tags=["web_views"])
    main_app.include_router(blog_views.router, tags=["web_views"])
    main_app.include_router(contact_view.router, tags=["web_views"])
    main_app.include_router(captcha_apis.router, tags=["web_views"])
    main_app.include_router(auth_views.router, tags=["web_views"])
    main_app.include_router(admin_views.router, tags=["web_views"])
    main_app.include_router(profile_views.router, tags=["web_views"])
    main_app.include_router(member_views.router, tags=["web_views"])
    main_app.include_router(payment_apis.router, tags=["payments"])
    main_app.include_router(seo_views.router, tags=["seo"])

if __name__ == '__main__':
    configure()
    uvicorn.run(main_app,
                host=settings.CONF_MAIN_APP_HOST,
                port=settings.CONF_MAIN_APP_PORT,
                log_level=settings.CONF_DEBUG_LEVEL,
                ssl_keyfile=settings.CONF_SSL_KEYFILE,
                ssl_certfile=settings.CONF_SSL_CERTFILE,
                log_config="logging.conf")
else:
    configure()
