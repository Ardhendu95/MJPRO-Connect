"""
schemas.py
Pydantic models — used for validating API request/response bodies.
"""

from pydantic import BaseModel
from typing import Optional


class ChatRequest(BaseModel):
    session_id: str          # unique id for the chat session (frontend generates this, e.g. a UUID)
    message: str              # the user's message


class ChatResponse(BaseModel):
    session_id: str
    reply: str


class LeadCreate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    company: Optional[str] = None


class LeadOut(BaseModel):
    id: str
    name: Optional[str]
    email: Optional[str]
    phone: Optional[str]
    company: Optional[str]
    interest_level: str
    status: str
    summary: Optional[str]

    class Config:
        from_attributes = True
