# mjPROConnect — AI Sales Chat Agent (Backend)

This is the FastAPI + Gemini 2.5 Pro + PostgreSQL backend for the mjPROConnect
AI sales chat agent, based on the Process Overview doc from HR.

## Folder structure

```
mjproconnect-agent/
├── app/
│   ├── main.py            <- FastAPI app entrypoint
│   ├── config.py          <- loads .env settings
│   ├── database.py        <- SQLAlchemy async DB setup
│   ├── models.py          <- database tables (Lead, Conversation, Message, Product)
│   ├── schemas.py         <- request/response validation
│   ├── gemini_service.py  <- Gemini + tool calling logic
│   └── routers/
│       ├── chat.py        <- POST /chat endpoint
│       └── leads.py       <- lead capture/admin endpoints
├── seed_data.py            <- adds sample products to try the agent
├── requirements.txt
└── .env                     <- your API key + database URL (already set up)
```

## How to run (Windows, cmd)

1. Copy all these files into your existing `mjproconnect-agent` project folder
   on Desktop — **keep your existing `.env` and `venv` folder as they are.**
   The `app` folder should sit next to `venv` and `.env`.

2. Open Command Prompt, activate your virtual environment:
   ```
   cd Desktop\mjproconnect-agent
   venv\Scripts\activate
   ```

3. (First time only) Add sample product data:
   ```
   py seed_data.py
   ```
   You should see: `Seeded 3 sample products successfully.`

4. Start the server:
   ```
   py -m uvicorn app.main:app --reload
   ```

5. Open your browser and go to:
   ```
   http://127.0.0.1:8000/docs
   ```
   This is an interactive API playground (Swagger UI) — you can test every
   endpoint directly from the browser.

6. Try the chat endpoint (`POST /chat`) with a body like:
   ```json
   {
     "session_id": "test-session-1",
     "message": "What products do you offer?"
   }
   ```
   Gemini should call the `get_product_info` tool, read from PostgreSQL,
   and reply with the product list.

## What each part does (maps to the Process Overview doc)

| Process step          | Code location                          |
|------------------------|-----------------------------------------|
| User Query              | `POST /chat` in `routers/chat.py`      |
| NLU + AI Reasoning      | Gemini call in `gemini_service.py`     |
| Tool Calling             | `get_product_info` function + tool declaration |
| PostgreSQL Retrieval     | SQLAlchemy query inside `get_product_info` |
| Context Integration      | `history` loaded from `Message` table  |
| Response Generation      | Second Gemini call in `generate_reply` |
| Persistence               | Messages/Leads saved via SQLAlchemy   |

## Troubleshooting

- **"GEMINI_API_KEY is missing" error** → check your `.env` file has the key set correctly, no quotes needed.
- **Database connection error** → make sure PostgreSQL service is running (it should auto-start with Windows), and your password in `.env` matches what you set with `CREATE USER`.
- **`uvicorn` not found** → make sure your `venv` is activated (you should see `(venv)` in the prompt) before running any `py` or `pip` commands.
