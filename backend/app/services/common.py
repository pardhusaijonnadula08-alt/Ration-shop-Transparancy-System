"""Shared service-layer helpers for safe database commits and query escaping."""

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session


def commit_or_handle_db_error(
    db: Session,
    *,
    conflict_detail: str = "Operation violates a database uniqueness or integrity constraint.",
) -> None:
    """Commit the active transaction, converting DB errors into safe HTTP exceptions."""
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=conflict_detail,
        ) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="A database error occurred while processing the request.",
        ) from exc


def escape_like_pattern(term: str) -> str:
    """Escape SQL LIKE wildcards so literal user search terms match safely."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
