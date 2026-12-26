# TiffinGenie (Twiggy Genie)

Order food from any MCP-capable assistant, or from Genie, our own web chat.

**Live app:** ADD-YOUR-URL
**MCP endpoint:** ADD-YOUR-URL/mcp (Streamable HTTP, bearer token)

The free host sleeps when idle, so the first request can take about a minute. Accounts and orders reset when the server restarts.

## Run locally (Windows, cmd or PowerShell)

    py -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    copy .env.example .env        (then put your LLM key in .env)
    python -m app.seed
    python -m uvicorn app.server:app

Open http://127.0.0.1:8000. API docs are at /docs.

## Get a test token

Send `POST /api/eval/token` with:

    {"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500}

The returned `token` is the MCP bearer token. `diet` is veg, jain, eggetarian or nonveg.

## Connect an MCP client

    npx @modelcontextprotocol/inspector --cli --server-url http://127.0.0.1:8000/mcp --transport http --header "Authorization: Bearer YOUR_TOKEN" --method tools/list

Tools: search_restaurants, get_menu, add_to_cart, view_cart, preview_order, place_order, track_order, cancel_order.

## Tests

    python -m pytest -q        (unit tests)
    python check_app.py        (end to end, needs a running server, no AI calls)

`check_app.py` skips some checks, or stops, when restaurants are closed.

## Eval results

Not run yet.

## Known limitations

- The profile cannot be edited on screen. Allergies or a stricter diet typed in chat are saved.
- Chat restriction detection is English keyword matching. Hinglish is not covered.
- Tool calls stream live; reply text arrives all at once.
- Order status is simulated (30 seconds per stage) and the page polls for it.
- Delivery time assumes 20 km/h in a straight line. No delivery fee, tax or payment.
- Chat memory is held in the server process and is lost on restart.
