"""
routers/chat.py
The main /chat endpoint — this is what the frontend/widget calls
every time the user sends a message.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.schemas import ChatRequest, ChatResponse
from app.models import Conversation, Message
from app.gemini_service import generate_reply
from app.security import verify_api_key

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def chat(payload: ChatRequest, db: AsyncSession = Depends(get_db), _: None = Depends(verify_api_key)):
    # 1. Find or create the conversation for this session
    stmt = select(Conversation).where(Conversation.session_id == payload.session_id)
    result = await db.execute(stmt)
    conversation = result.scalar_one_or_none()

    if conversation is None:
        conversation = Conversation(session_id=payload.session_id)
        db.add(conversation)
        await db.flush()  # gets conversation.id without committing yet

    # 2. Load prior messages for context (Context Integration step)
    stmt = select(Message).where(Message.conversation_id == conversation.id).order_by(Message.created_at)
    result = await db.execute(stmt)
    past_messages = result.scalars().all()

    history = [{"role": m.role, "text": m.content} for m in past_messages]

    # 3. Save the incoming user message
    user_msg = Message(conversation_id=conversation.id, role="user", content=payload.message)
    db.add(user_msg)

 
     # 4. Ask Gemini for a reply (this handles NLU + reasoning + tool calling)
    reply_text = await generate_reply(
        db=db,
        conversation_id=conversation.id,
        history=history,
        user_message=payload.message,
    )

    # 5. Save the assistant's reply
    assistant_msg = Message(conversation_id=conversation.id, role="model", content=reply_text)
    db.add(assistant_msg)

    # 6. Commit everything (conversation, user message, assistant message, any lead updates)
    await db.commit()

    # 7. Return the response in the shape ChatResponse expects
    return ChatResponse(session_id=payload.session_id, reply=reply_text)


