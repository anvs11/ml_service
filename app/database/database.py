from sqlmodel import SQLModel, create_engine, Session
from .config import get_settings

settings = get_settings()
engine = create_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_pre_ping=True
)

def init_db(drop_all: bool = False) -> None:
    """
    Создаёт таблицы в БД
    """
    if drop_all:
        SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)

def get_session():
    """
    Генератор сессии для FastAPI
    """
    with Session(engine) as session:
        yield session