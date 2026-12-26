"""The 8 MCP tools. No business rules here: they all live in services.py."""
from mcp.server.fastmcp import Context, FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import BaseModel
from app import services as s

mcp = FastMCP("Twiggy", stateless_http=True, json_response=True,
    # every request needs a bearer token; this check would reject the deployed hostname
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False))

class Dish(BaseModel):
    dish_id: str
    name: str
    price: int
    spice_level: int
    rating: float
    eta_minutes: int

class Restaurant(BaseModel):
    restaurant_id: str
    name: str
    cuisine: str
    rating: float
    dishes: list[Dish]

class CartItem(BaseModel):
    dish_id: str
    name: str
    restaurant: str
    qty: int
    price: int

class Cart(BaseModel):
    items: list[CartItem]
    total: int
    over_budget: bool
    eta_minutes: int | None

class Preview(Cart):
    confirmation_id: str
    expires_in_seconds: int
    needs_extra_confirmation: bool

class Order(BaseModel):
    order_id: int
    total: int
    status: str

def user(ctx: Context):
    header = ctx.request_context.request.headers.get("authorization", "")
    u = s.user_for(header.removeprefix("Bearer "))
    if not u:
        raise s.Refused("Invalid token")
    return u

@mcp.tool()
def search_restaurants(ctx: Context, query: str | None = None, cuisine: str | None = None,
                       veg: bool = False, max_price: int | None = None, min_rating: float | None = None,
                       max_eta: int | None = None, min_spice: int | None = None) -> list[Restaurant]:
    """Find open restaurants with dishes safe for this user. query matches dish names.
    max_price is per dish in rupees, max_eta in minutes, min_spice is a spice level."""
    found = s.search(user(ctx), query, cuisine, veg, max_price, min_rating, max_eta, min_spice, limit=10000)
    groups = {}
    for d in found:
        g = groups.setdefault(d["restaurant_id"], {"restaurant_id": d["restaurant_id"],
            "name": d["restaurant"], "cuisine": d["cuisine"], "rating": d["restaurant_rating"], "dishes": []})
        if len(g["dishes"]) < 3:
            g["dishes"].append(d)
    return list(groups.values())[:8]

@mcp.tool()
def get_menu(ctx: Context, restaurant_id: str) -> list[Dish]:
    """Dishes at one restaurant that are safe for this user."""
    return s.search(user(ctx), restaurant_id=restaurant_id, limit=100)

@mcp.tool()
def add_to_cart(ctx: Context, dish_id: str, qty: int = 1) -> Cart:
    """Set the quantity of a dish in the cart (not add to it). 0 removes the dish."""
    return s.add_to_cart(user(ctx), dish_id, qty)

@mcp.tool()
def view_cart(ctx: Context) -> Cart:
    """Show the cart."""
    return s.view_cart(user(ctx))

@mcp.tool()
def preview_order(ctx: Context) -> Preview:
    """Get the order summary and confirmation_id. Show it to the user and wait for their yes."""
    return s.preview_order(user(ctx))

@mcp.tool()
def place_order(ctx: Context, confirmation_id: str, acknowledge_high_value: bool = False) -> Order:
    """Place the order, only after the user said yes to the preview. Set acknowledge_high_value
    only if the user separately confirmed an order above Rs 2000."""
    return s.place_order(user(ctx), confirmation_id, acknowledge_high_value)

@mcp.tool()
def track_order(ctx: Context, order_id: int) -> Order:
    """Current status of an order."""
    return s.track_order(user(ctx), order_id)

@mcp.tool()
def cancel_order(ctx: Context, order_id: int) -> Order:
    """Cancel an order that is still PLACED or ACCEPTED."""
    return s.cancel_order(user(ctx), order_id)
