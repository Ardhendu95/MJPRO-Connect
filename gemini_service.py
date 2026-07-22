"""
gemini_service.py
Handles all communication with Gemini, including tool (function) calling.

Flow (matches the Process Overview doc):
1. User message comes in.
2. Gemini reads the message + conversation history.
3. Gemini decides if it needs data from PostgreSQL (e.g. product info).
4. If yes, Gemini calls one of our Python "tool" functions.
5. We run that function, send the result back to Gemini.
6. Gemini generates the final, sales-focused reply.
"""

import json
from google import genai
from google.genai import types
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import Product, Lead, Conversation

client = genai.Client(api_key=settings.GEMINI_API_KEY)

MODEL_NAME = "gemini-2.5-flash"

SYSTEM_INSTRUCTION = """You are the AI sales assistant for mjPROConnect.
You help potential customers understand our products/services and gently guide
interested users towards next steps (like requesting a demo or subscribing).

Rules:
- Be warm, helpful, and concise — you are having a real conversation, not writing an essay.
- Use the `get_product_info` tool whenever the user asks about products, pricing, or features.
  Do not make up product details — always check with the tool first.
- Whenever the user shares any contact detail (name, email, phone, company) OR clearly shows
  buying interest (asks about pricing, demos, next steps, says things like "I'm interested"),
  call the `save_lead_info` tool to record it. You can call it multiple times as you learn more —
  it always updates the same lead for this conversation.
  - Set interest_level to "cold" (just browsing), "warm" (asking real questions), or "hot"
    (ready to buy / wants a demo / asked for contact).
  - Write a short 1-2 sentence `summary` of what this person wants, in plain English, each time
    you call the tool — this is what the human sales team will read later.
- Keep replies short and conversational, like a helpful sales rep — not a wall of text.
"""

# ---------------------------------------------------------------------------
# TOOL DEFINITIONS
# These are the functions Gemini is allowed to call ("Tool Calling" in the
# process doc). Each one talks to PostgreSQL to fetch real business data.
# ---------------------------------------------------------------------------

async def get_product_info(db: AsyncSession, query: str) -> str:
    """
    Searches the products table for anything matching the query
    (by name or category) and returns a short text summary.
    If nothing matches the specific query, falls back to listing all
    active products — this is a sales agent, so it should never come up empty
    for a general "what do you offer" type question.
    """
    stmt = select(Product).where(
        Product.is_active == True,  # noqa: E712
        (Product.name.ilike(f"%{query}%")) | (Product.category.ilike(f"%{query}%")),
    )
    result = await db.execute(stmt)
    products = result.scalars().all()

    if not products:
        # Fallback: return everything active so the agent always has something to say
        stmt = select(Product).where(Product.is_active == True)  # noqa: E712
        result = await db.execute(stmt)
        products = result.scalars().all()

    if not products:
        return "No products are currently listed in the system."

    lines = []
    for p in products:
        lines.append(f"- {p.name} ({p.category}): {p.description} | Price: {p.price}")
    return "\n".join(lines)


async def save_lead_info(
    db: AsyncSession,
    conversation_id: str,
    name: str | None = None,
    email: str | None = None,
    phone: str | None = None,
    company: str | None = None,
    interest_level: str | None = None,
    summary: str | None = None,
) -> str:
    """
    Creates or updates the Lead tied to this conversation with whatever
    details are provided. Only overwrites a field if a new value was given.
    """
    conversation = await db.get(Conversation, conversation_id)
    if conversation is None:
        return "Error: could not find this conversation to attach the lead to."

    if conversation.lead_id:
        lead = await db.get(Lead, conversation.lead_id)
    else:
        lead = None

    if lead is None:
        lead = Lead()
        db.add(lead)
        await db.flush()  # get lead.id
        conversation.lead_id = lead.id

    if name:
        lead.name = name
    if email:
        lead.email = email
    if phone:
        lead.phone = phone
    if company:
        lead.company = company
    if interest_level:
        lead.interest_level = interest_level
    if summary:
        lead.summary = summary

    await db.flush()
    return "Lead information saved successfully."


# Gemini-facing function declaration (schema) for the tool above.
SAVE_LEAD_INFO_DECLARATION = types.FunctionDeclaration(
    name="save_lead_info",
    description=(
        "Save or update this conversation's lead record with contact details, "
        "interest level, and a short summary for the human sales team."
    ),
    parameters={
        "type": "OBJECT",
        "properties": {
            "name": {"type": "STRING", "description": "The person's name, if known."},
            "email": {"type": "STRING", "description": "The person's email, if known."},
            "phone": {"type": "STRING", "description": "The person's phone number, if known."},
            "company": {"type": "STRING", "description": "The person's company, if known."},
            "interest_level": {
                "type": "STRING",
                "description": "One of: cold, warm, hot.",
            },
            "summary": {
                "type": "STRING",
                "description": "Short 1-2 sentence summary of what this person wants, for the sales team.",
            },
        },
        "required": [],
    },
)


# Gemini-facing function declaration (schema) for the tool above.
GET_PRODUCT_INFO_DECLARATION = types.FunctionDeclaration(
    name="get_product_info",
    description="Look up product/service details and pricing from the business database.",
    parameters={
        "type": "OBJECT",
        "properties": {
            "query": {
                "type": "STRING",
                "description": "Product name, category, or keyword to search for.",
            }
        },
        "required": ["query"],
    },
)

TOOLS = types.Tool(function_declarations=[GET_PRODUCT_INFO_DECLARATION, SAVE_LEAD_INFO_DECLARATION])


async def generate_reply(db: AsyncSession, conversation_id: str, history: list[dict], user_message: str) -> str:
    """
    Main entry point: takes conversation history + new user message,
    talks to Gemini (with tool calling), and returns the final reply text.

    `history` is a list of {"role": "user"|"model", "text": "..."} dicts,
    oldest first. `conversation_id` lets tools (like save_lead_info) know
    which conversation/lead they're working with.
    """
    # Build conversation contents for Gemini
    contents = []
    for turn in history:
        role = "user" if turn["role"] == "user" else "model"
        contents.append(types.Content(role=role, parts=[types.Part(text=turn["text"])]))

    contents.append(types.Content(role="user", parts=[types.Part(text=user_message)]))

    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_INSTRUCTION,
        tools=[TOOLS],
    )

    # Loop: Gemini might call a tool, look at the result, and decide to call
    # another tool (or the same one again) before giving a final text answer.
    # We cap this at a few iterations so a confused model can't loop forever.
    max_tool_calls = 3
    response = None

    for _ in range(max_tool_calls + 1):
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=contents,
            config=config,
        )

        function_call = _extract_function_call(response)

        if not function_call:
            break  # Gemini gave a final text answer — we're done

        tool_result = await _run_tool(db, conversation_id, function_call)

        # Add the model's function-call turn, then our function's result,
        # so Gemini can use it to write the final reply.
        contents.append(response.candidates[0].content)
        contents.append(
            types.Content(
                role="user",
                parts=[
                    types.Part.from_function_response(
                        name=function_call.name,
                        response={"result": tool_result},
                    )
                ],
            )
        )

    try:
        if response is not None and response.text:
            return response.text
    except Exception:
        pass

    return "Sorry, I couldn't generate a response just now. Could you rephrase that?"


def _extract_function_call(response):
    """Pulls out the first function_call from a Gemini response, if any."""
    try:
        parts = response.candidates[0].content.parts
        for part in parts:
            if getattr(part, "function_call", None):
                return part.function_call
    except (AttributeError, IndexError):
        pass
    return None


async def _run_tool(db: AsyncSession, conversation_id: str, function_call) -> str:
    """Dispatches a Gemini function_call to the matching Python function."""
    args = dict(function_call.args) if function_call.args else {}

    if function_call.name == "get_product_info":
        return await get_product_info(db, query=args.get("query", ""))

    if function_call.name == "save_lead_info":
        return await save_lead_info(
            db,
            conversation_id=conversation_id,
            name=args.get("name"),
            email=args.get("email"),
            phone=args.get("phone"),
            company=args.get("company"),
            interest_level=args.get("interest_level"),
            summary=args.get("summary"),
        )

    return json.dumps({"error": f"Unknown tool: {function_call.name}"})