from sqlmodel import create_engine, Session

from config.settings import settings

# SQLite needs check_same_thread disabled because FastAPI may use the
# session in a different thread to the one that created it
connect_args = {}
if settings.CONF_DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(
    settings.CONF_DATABASE_URL,
    connect_args=connect_args,
    echo=True
)

def get_session_db():
    with Session(engine) as session:
        yield session
