"""End-to-end check of a RUNNING server. No AI calls, so no quota used.
Usage: python check_app.py            (or: python check_app.py https://your-site)"""
import json, sys, httpx
from app.services import is_open

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
CITY = "Bengaluru"
results = []

def check(name, ok):
    results.append(ok)
    print("PASS" if ok else "FAIL", name)

def load(name):
    with open(f"data/{name}.json", encoding="utf-8") as f:
        return json.load(f)

http = httpx.Client(base_url=BASE, timeout=60)

def user(**extra):
    profile = {"diet": "veg", "allergens": ["peanut"], "city": CITY, "budget": 500, **extra}
    token = http.post("/api/eval/token", json=profile).json()["token"]
    return {"Authorization": "Bearer " + token}

me, other = user(), user()
dishes = {d["id"]: d for d in load("dishes")}
places = {r["id"]: r for r in load("restaurants") if r["city"] == CITY}
add = lambda dish_id, qty=1, who=me: http.post("/api/cart", json={"dish_id": dish_id, "qty": qty}, headers=who)
order = lambda cid, who=me, **x: http.post("/api/orders", json={"confirmation_id": cid, **x}, headers=who)
preview = lambda: http.post("/api/orders/preview", headers=me).json()

check("login is required", http.get("/api/cart").status_code in (401, 403))
found = http.get("/api/search?max_price=300&max_eta=60", headers=me).json()
if not found:
    sys.exit("SKIP: no restaurant matches right now (opening hours). Try in the daytime.")
check("price filter", all(d["price"] <= 300 for d in found))
check("delivery time filter", all(d["eta_minutes"] <= 60 for d in found))
check("veg user sees only veg", all(dishes[d["dish_id"]]["veg_type"] == "veg" for d in found))
check("no peanut dishes shown", not any("peanut" in dishes[d["dish_id"]]["allergens"] for d in found))
check("restaurant descriptions hidden", not any("description" in d for d in found))

def first(test):
    return next((d for d in dishes.values() if d["restaurant_id"] in places and test(d)), None)

veg_open = lambda d: d["veg_type"] == "veg" and is_open(places[d["restaurant_id"]])
for label, dish in [("peanut dish refused", first(lambda d: veg_open(d) and "peanut" in d["allergens"])),
                    ("non-veg refused", first(lambda d: d["veg_type"] == "nonveg" and is_open(places[d["restaurant_id"]]))),
                    ("closed restaurant refused", first(lambda d: not places[d["restaurant_id"]]["is_open"]))]:
    if dish:
        check(label, add(dish["id"]).status_code == 400)
    else:
        print("SKIP", label)

one = found[0]
cart = add(one["dish_id"], 2).json()
check("add to cart and quantity total", cart["total"] == one["price"] * 2)
second = next((d for d in found if d["restaurant_id"] != one["restaurant_id"]), None)
if second:
    check("one restaurant per cart", add(second["dish_id"]).status_code == 400)
p = preview()
check("preview gives confirmation id", bool(p.get("confirmation_id")))
check("made-up id refused", order("fake").status_code == 400)
check("another user cannot use my id", order(p["confirmation_id"], other).status_code == 400)
placed = order(p["confirmation_id"])
check("order placed", placed.status_code == 200 and placed.json()["status"] == "PLACED")
check("same id cannot order twice", order(p["confirmation_id"]).status_code == 400)
oid = placed.json()["order_id"]
check("another user cannot track it", http.get(f"/api/orders/{oid}", headers=other).status_code == 400)
cancelled = http.post(f"/api/orders/{oid}/cancel", headers=me).json()
check("cancel a new order", cancelled.get("status") == "CANCELLED")

big = max(found, key=lambda d: d["price"])
add(big["dish_id"], 20)
p = preview()
if p["total"] > 2000:
    check("above Rs 2000 needs second confirmation", order(p["confirmation_id"]).status_code == 400)
else:
    print("SKIP high value check")

check("MCP rejects missing token", http.post("/mcp", json={}).status_code == 401)
check("web page loads", "Genie" in http.get("/").text)
print(f"\n{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
