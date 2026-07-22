"""
main.py
FastAPI application entrypoint.

Run locally with:
    uvicorn app.main:app --reload

Then open http://127.0.0.1:8000/docs to test the API.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager

from app.database import init_db
from app.routers import chat, leads
from app.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once when the server starts — creates DB tables if they don't exist
    await init_db()
    yield
    # (nothing needed on shutdown for now)


app = FastAPI(title=settings.APP_NAME, lifespan=lifespan)

# Allow the chat widget (served from this same app, or from any website
# it gets embedded into later) to call the API from the browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router)
app.include_router(leads.router)

# Serves the chat widget files — visit http://127.0.0.1:8000/static/widget.html
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
async def root():
    return {"status": "ok", "app": settings.APP_NAME, "env": settings.APP_ENV}


@app.get("/health")
async def health():
    return {"status": "healthy"}
