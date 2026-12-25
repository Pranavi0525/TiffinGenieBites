from typing import Literal
from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi import HTTPException
from pydantic import BaseModel, Field
from app import services as s

app = FastAPI(title="Twiggy Commerce API")
bearer = HTTPBearer()

class Profile(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: list[str] = []
    city: str
    budget: int = Field(500, gt=0)
    address: str = ""
    lat: float | None = None
    lng: float | None = None

class Login(BaseModel):
    email: str = Field(min_length=3)
    password: str = Field(min_length=8)

class Signup(Login):
    profile: Profile

class Item(BaseModel):
    dish_id: str
    qty: int = 1

class Place(BaseModel):
    confirmation_id: str
    acknowledge_high_value: bool = False

def me(c: HTTPAuthorizationCredentials = Depends(bearer)):
    user = s.user_for(c.credentials)
    if not user:
        raise HTTPException(401, "Invalid token")
    return user

@app.exception_handler(s.Refused)
def refused(_, e):
    return JSONResponse({"error": str(e)}, status_code=400)

@app.post("/api/signup")
def signup(b: Signup):
    return {"token": s.create_user(b.profile.model_dump(), b.email.lower(), b.password)}

@app.post("/api/login")
def login(b: Login):
    return {"token": s.login(b.email.lower(), b.password)}

@app.post("/api/eval/token")
def eval_token(p: Profile):
    return {"token": s.create_user(p.model_dump())}

@app.get("/api/search")
def search(query: str | None = None, cuisine: str | None = None, veg: bool = False,
           max_price: int | None = None, min_rating: float | None = None, max_eta: int | None = None,
           min_spice: int | None = None, restaurant_id: str | None = None, u=Depends(me)):
    return s.search(u, query, cuisine, veg, max_price, min_rating, max_eta, min_spice, restaurant_id)

@app.get("/api/cart")
def cart(u=Depends(me)):
    return s.view_cart(u)

@app.post("/api/cart")
def add(b: Item, u=Depends(me)):
    return s.add_to_cart(u, b.dish_id, b.qty)

@app.post("/api/orders/preview")
def preview(u=Depends(me)):
    return s.preview_order(u)

@app.post("/api/orders")
def place(b: Place, u=Depends(me)):
    return s.place_order(u, b.confirmation_id, b.acknowledge_high_value)

@app.get("/api/orders/{order_id}")
def track(order_id: int, u=Depends(me)):
    return s.track_order(u, order_id)

@app.post("/api/orders/{order_id}/cancel")
def cancel(order_id: int, u=Depends(me)):
    return s.cancel_order(u, order_id)
