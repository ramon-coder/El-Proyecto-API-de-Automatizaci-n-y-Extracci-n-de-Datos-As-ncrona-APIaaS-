import hashlib
import secrets
from typing import Optional

from fastapi import HTTPException, Security
from fastapi.security.api_key import APIKeyHeader
from starlette.status import HTTP_403_FORBIDDEN

from app.config import settings

API_KEY_HEADER = APIKeyHeader(name="X-API-Key", auto_error=False)


def create_api_key() -> str:
    """Generate a secure API key"""
    return secrets.token_urlsafe(32)


def verify_api_key(api_key: str = Security(API_KEY_HEADER)):
    """Verify the provided API key"""
    if not api_key:
        raise HTTPException(
            status_code=HTTP_403_FORBIDDEN,
            detail="API key is required"
        )
    
    # In production, this should check against a database of valid API keys
    # For demo purposes, we'll use a simple check
    if api_key != "demo-api-key":
        raise HTTPException(
            status_code=HTTP_403_FORBIDDEN,
            detail="Invalid API key"
        )
    
    return api_key
