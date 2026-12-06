from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from config.settings import settings


class Base(DeclarativeBase):
    pass


def create_database_engine():

    database_url = settings.database_url

    if database_url.startswith("sqlite:///"):
        database_path = database_url.replace(
            "sqlite:///",
            "",
            1,
        )

        path = Path(database_path)

        if not path.is_absolute():
            path = Path.cwd() / path

        path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

    return create_engine(
        database_url,
        echo=settings.debug,
        future=True,
        connect_args=(
            {"check_same_thread": False}
            if database_url.startswith("sqlite")
            else {}
        ),
    )


engine = create_database_engine()

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


def get_session():
    with SessionLocal() as session:
        yield session


def create_tables():
    from src.infrastructure.database import models

    Base.metadata.create_all(bind=engine)