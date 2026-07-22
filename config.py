"""
config.py
Loads environment variables from .env and exposes them as settings.
"""

import os
from dotenv import load_dotenv

# Load variables from .env file into the environment
load_dotenv()


class Settings:
    # Gemini API
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")

    # Widget/API security key
    WIDGET_API_KEY: str = os.getenv("WIDGET_API_KEY", "")

    # PostgreSQL connection string (async, used by SQLAlchemy + asyncpg)
    DATABASE_URL: str = os.getenv("DATABASE_URL", "")

    # App settings
    APP_NAME: str = "mjPROConnect AI Sales Agent"
    APP_ENV: str = os.getenv("APP_ENV", "development")


settings = Settings()

# Basic startup validation — fail loudly if critical config is missing
if not settings.GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY is missing. Please set it in your .env file.")

if not settings.DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing. Please set it in your .env file.")