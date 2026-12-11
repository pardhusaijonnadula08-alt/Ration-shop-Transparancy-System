# """MySQL SQLAlchemy engine, session factory, and connectivity helper."""

# from collections.abc import Generator

# from sqlalchemy import create_engine, text
# from sqlalchemy.exc import SQLAlchemyError
# from sqlalchemy.orm import Session, sessionmaker

# from app.core.config import get_settings

# settings = get_settings()

# engine = create_engine(
#     settings.sqlalchemy_database_uri,
#     pool_pre_ping=True,
#     pool_recycle=3600,
#     echo=settings.DEBUG,
# )

# SessionLocal = sessionmaker(
#     bind=engine,
#     autocommit=False,
#     autoflush=False,
#     expire_on_commit=False,
# )


# def get_db() -> Generator[Session, None, None]:
#     """Yield a scoped database session per FastAPI request."""
#     db = SessionLocal()
#     try:
#         yield db
#     finally:
#         db.close()


# def check_database_connection() -> tuple[bool, str]:
#     """Execute a lightweight SELECT 1 query to verify live MySQL connectivity."""
#     try:
#         with engine.connect() as connection:
#             connection.execute(text("SELECT 1"))
#         return True, "MySQL connection verified"
#     except SQLAlchemyError as exc:
#         return False, str(exc)



"""SQLAlchemy engine, session factory, and connectivity helper."""

import ssl
from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()

connect_args = {}

if settings.DB_SSL_CA:
    connect_args["ssl"] = ssl.create_default_context(
        cafile=settings.DB_SSL_CA
    )

engine = create_engine(
    settings.sqlalchemy_database_uri,
    pool_pre_ping=True,
    pool_recycle=3600,
    echo=settings.DEBUG,
    connect_args=connect_args,
)

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    """Yield a scoped database session per FastAPI request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database_connection() -> tuple[bool, str]:
    """Verify database connectivity."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True, "Database connection verified"
    except SQLAlchemyError as exc:
        return False, str(exc)
