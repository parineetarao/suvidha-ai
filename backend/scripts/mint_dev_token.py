"""CLI to mint a long-lived access token for an existing citizen user, for
testing the API by hand (curl, HTTPie, Postman) without going through the
OTP login flow.

The frontend does NOT use this: it logs in through /auth/verify-otp and
renews its session from the refresh cookie (frontend/lib/api-client.ts).

Usage (from backend/):
    python -m scripts.mint_dev_token --user-id <uuid> [--ttl-days 7]
    curl -H "Authorization: Bearer <token>" http://localhost:8000/api/v1/applications

Dev only — never mint long-lived tokens against a production database.
"""
import argparse

# Must come before any model import (circular-import guard, see app/main.py).
import app.db.base  # noqa: F401

from app.config import settings
from app.core.security import create_access_token
from app.db.session import SessionLocal
from app.models.user import User


def mint(user_id: str, ttl_days: int) -> str:
    db = SessionLocal()
    try:
        user = db.get(User, user_id)
        if user is None:
            raise SystemExit(f"No user with id {user_id} — look it up in the users table.")
    finally:
        db.close()

    settings.jwt_access_ttl_min = ttl_days * 24 * 60
    return create_access_token(user_id, roles=["user"])


def main() -> None:
    parser = argparse.ArgumentParser(description="Mint a long-lived dev access token for API testing")
    parser.add_argument("--user-id", required=True, help="Existing user's UUID (see users table)")
    parser.add_argument("--ttl-days", type=int, default=7, help="Token lifetime in days (default: 7)")
    args = parser.parse_args()

    print(mint(args.user_id, args.ttl_days))
    print('\nUse as a header: Authorization: Bearer <token above>')


if __name__ == "__main__":
    main()
