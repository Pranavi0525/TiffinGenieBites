# Architecture

    Browser -> Genie (app/genie.py) -> MCP server /mcp -> services.py -> SQLite
    Outside assistant ---------------> MCP server /mcp
    REST API /api -------------------------------------> services.py

One FastAPI process. All business rules are in `services.py`, so REST, MCP and Genie behave the same. Genie has no private ordering path: it calls the same MCP tools as an outside client.

## Safety is in code

- **Diet and allergens** (`guardrails.py`): applied to search, add to cart, preview and place. Unknown allergens block the dish.
- **Injected text**: restaurant descriptions are stored but never returned by any tool.
- **Confirmation id**: tied to the user and a cart snapshot, valid 5 minutes, single use. A changed cart needs a new preview.
- **Above Rs 2000**: place_order also needs `acknowledge_high_value`.
- **Consent in Genie**: the model is not given place_order. Code calls it only after a clear "yes" to a preview, and asks twice above Rs 2000.

## Limit of that guarantee

For an outside MCP client, the server can prove that a preview happened, not that a person said yes. That client could call preview and place back to back, and set `acknowledge_high_value` itself. Its own tool-approval screen is the remaining safeguard.

## Ask or act

The system prompt tells the model to ask one short question when an essential detail is missing (what to eat, or what "it" means) and otherwise to act. This part is model behaviour, not a code guarantee.
