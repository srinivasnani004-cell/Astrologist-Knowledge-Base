
import os
import secrets

from dotenv import load_dotenv
from fastapi import Header, HTTPException, status

load_dotenv()


def verify_api_key(
    api_key: str | None,
    environment_variable: str,
):
    configured_key = os.getenv(environment_variable)

    if not configured_key:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="API authentication is not configured.",
        )

    if not api_key or not secrets.compare_digest(
        api_key,
        configured_key,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key.",
        )

    return True


def require_gopi_api_key(
    api_key: str | None = Header(
        default=None,
        alias="X-API-Key",
    ),
):
    return verify_api_key(api_key, "KNOWLEDGE_API_KEY")


def require_internal_api_key(
    api_key: str | None = Header(
        default=None,
        alias="X-API-Key",
    ),
):
    return verify_api_key(api_key, "INTERNAL_KNOWLEDGE_API_KEY")
