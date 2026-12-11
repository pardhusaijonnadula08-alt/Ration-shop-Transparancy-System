r"""Development-only CLI utility to create an initial administrator account.

Usage (from the `backend` directory):
    .\.venv\Scripts\python.exe -m scripts.create_dev_admin

This script refuses to run outside development environments and never
hardcodes default credentials.
"""

import argparse
import getpass
import sys

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.admin import Admin
from app.schemas.admin import AdminCreate

_ALLOWED_DEV_ENVS = {"development", "dev", "local"}


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create an initial administrator account for local development."
    )
    parser.add_argument("--full-name", help="Administrator full name")
    parser.add_argument("--email", help="Administrator email address")
    return parser.parse_args()


def main() -> int:
    settings = get_settings()
    if settings.APP_ENV.strip().lower() not in _ALLOWED_DEV_ENVS:
        print(
            f"Refusing to run in APP_ENV={settings.APP_ENV!r}. "
            "This utility is restricted to development environments only.",
            file=sys.stderr,
        )
        return 1

    args = _parse_args()
    full_name = (args.full_name or input("Admin full name: ")).strip()
    email = (args.email or input("Admin email: ")).strip().lower()
    password = getpass.getpass("Admin password (min 8 chars, max 72 bytes): ")
    confirm_password = getpass.getpass("Confirm admin password: ")

    if password != confirm_password:
        print("Error: Passwords do not match.", file=sys.stderr)
        return 1

    try:
        validated = AdminCreate(full_name=full_name, email=email, password=password)
        password_hash = hash_password(validated.password)
    except (ValidationError, ValueError) as exc:
        print(f"Validation error: {exc}", file=sys.stderr)
        return 1

    db = SessionLocal()
    try:
        existing_admin = db.scalar(select(Admin).where(Admin.email == validated.email))
        if existing_admin is not None:
            print(
                f"An administrator with email {validated.email!r} already exists (id={existing_admin.id}).",
                file=sys.stderr,
            )
            return 1

        admin = Admin(
            full_name=validated.full_name,
            email=validated.email,
            password_hash=password_hash,
        )
        db.add(admin)
        db.commit()
        db.refresh(admin)
        print(
            f"Development administrator created successfully (id={admin.id}, email={admin.email})."
        )
        return 0
    except SQLAlchemyError as exc:
        db.rollback()
        print(f"Database error while creating administrator: {exc}", file=sys.stderr)
        return 1
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
