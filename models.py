"""
models.py
SQLAlchemy ORM models — defines the database tables.
"""

import uuid
import datetime

from sqlalchemy import Column, String, Text, DateTime, ForeignKey, Boolean, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


def gen_uuid():
    return str(uuid.uuid4())


class Lead(Base):
    """
    Represents a potential customer / lead captured through the chat agent.
    """
    __tablename__ = "leads"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    name = Column(String(255), nullable=True)
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    company = Column(String(255), nullable=True)

    interest_level = Column(String(50), default="unknown")  # e.g. cold / warm / hot
    status = Column(String(50), default="new")               # new / contacted / converted / lost
    summary = Column(Text, nullable=True)                    # AI-generated summary of the lead

    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    conversations = relationship("Conversation", back_populates="lead")


class Conversation(Base):
    """
    Represents a single chat session/thread with a user.
    """
    __tablename__ = "conversations"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    lead_id = Column(UUID(as_uuid=False), ForeignKey("leads.id"), nullable=True)

    session_id = Column(String(255), unique=True, index=True)  # client-provided session identifier
    started_at = Column(DateTime, default=datetime.datetime.utcnow)
    last_active_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    lead = relationship("Lead", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", order_by="Message.created_at")


class Message(Base):
    """
    Represents a single message (from user or assistant) within a conversation.
    """
    __tablename__ = "messages"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    conversation_id = Column(UUID(as_uuid=False), ForeignKey("conversations.id"), nullable=False)

    role = Column(String(20))       # "user" or "assistant"
    content = Column(Text)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    conversation = relationship("Conversation", back_populates="messages")


class Product(Base):
    """
    Example business data table — products/services mjPROConnect sells.
    Gemini's tool-calling reads from this table to answer product questions.
    """
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    price = Column(String(50), nullable=True)   # stored as string to keep it simple (e.g. "₹4,999/month")
    category = Column(String(100), nullable=True)
    is_active = Column(Boolean, default=True)
