"""
security.py
Simple API key check for widget requests.
"""

from fastapi import Header, HTTPException
from app.config import settings


async def verify_api_key(x_api_key: str = Header(...)):
    if x_api_key != settings.WIDGET_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")