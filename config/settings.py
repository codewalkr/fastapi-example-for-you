import pathlib
import secrets

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Project Directories
ROOT = pathlib.Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    CONF_API_V1_STR: str = "/api/v1"
    CONF_MAIN_APP_HOST: str = "0.0.0.0"
    CONF_MAIN_APP_PORT: int = 8000
    CONF_DEBUG_LEVEL: str = "debug"
    CONF_SSL_KEYFILE: str = "mnt/certs/www.exampleforyou.net.key"
    CONF_SSL_CERTFILE: str = "mnt/certs/www.exampleforyou.net.crt"
    CONF_DATABASE_URL: str = "sqlite:///mnt/db/exampleforyou.sqlite3"
    CONF_ENABLE_APIS: bool = False
    CONF_MAIN_DOMAIN: str = "https://localhost"
    CONF_IMAGE_UPLOADS_CONTEXT_PATH: str = "/uploads/"
    CONF_IMAGE_UPLOADS_FILE_PATH: str = "mnt/uploads/"
    CONF_MAIL_USERNAME: str = ""
    CONF_MAIL_PASSWORD: str = ""
    CONF_MAIL_SERVER: str = "smtp.example.com"
    CONF_MAIL_PORT: int = 587
    CONF_MAIL_STARTTLS: bool = True
    CONF_MAIL_FROM: str = "noreply@exampleforyou.net"
    CONF_MAIL_FROM_NAME: str = "ExampleForYou Website"
    CONF_MAIL_CONTACT_TO: str = "hello@exampleforyou.net"
    CONF_MAIL_DEV_MODE: bool = True
    # Set CONF_AUTH_SECRET_KEY in .env: the random default changes every restart
    CONF_AUTH_SECRET_KEY: str = Field(default_factory=lambda: secrets.token_hex(32))
    CONF_AUTH_ALGORITHM: str = "HS256"
    CONF_AUTH_EXPIRE_MINUTES: int = 60
    CONF_AUTH_COOKIE_SECURE: bool = True
    CONF_STRIPE_SECRET_KEY: str = ""
    CONF_STRIPE_PRICE: str = ""
    CONF_STRIPE_WEBHOOK_SECRET: str = ""
    CONF_STRIPE_API_BASE: str = "https://api.stripe.com"

settings = Settings()
