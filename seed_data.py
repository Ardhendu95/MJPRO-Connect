"""
seed_data.py
Run this once to add a few sample products to the database so you have
something for the chat agent to talk about.

Run with:
    py seed_data.py
"""

import asyncio
from app.database import AsyncSessionLocal, init_db
from app.models import Product


SAMPLE_PRODUCTS = [
    Product(
        name="mjPROConnect Starter",
        description="Basic AI sales chat agent for small businesses. Includes lead capture and 1 chatbot.",
        price="₹4,999/month",
        category="subscription",
    ),
    Product(
        name="mjPROConnect Pro",
        description="Advanced AI sales agent with CRM integration, analytics dashboard, and multi-channel support.",
        price="₹12,999/month",
        category="subscription",
    ),
    Product(
        name="mjPROConnect Enterprise",
        description="Custom AI sales solution with dedicated support, unlimited chatbots, and API access.",
        price="Contact sales for pricing",
        category="subscription",
    ),
]


async def seed():
    await init_db()
    async with AsyncSessionLocal() as db:
        for product in SAMPLE_PRODUCTS:
            db.add(product)
        await db.commit()
    print(f"Seeded {len(SAMPLE_PRODUCTS)} sample products successfully.")


if __name__ == "__main__":
    asyncio.run(seed())
