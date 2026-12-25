"""All business rules. The REST API, and later the MCP server, both call these."""
import hashlib, hmac, json, math, os, secrets, time
from datetime import datetime, timedelta, timezone
from app.db import connect, DB_PATH
from app.guardrails import block_reason, needs_extra_confirmation

IST = timezone(timedelta(hours=5, minutes=30))
SPEED_KMH, CONFIRM_TTL, STAGE_SECONDS = 20, 300, 30
STAGES = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]

class Refused(Exception):
    pass

def db():
    con = connect(os.getenv("TWIGGY_DB", DB_PATH))
    con.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, email TEXT UNIQUE, password TEXT,
      address TEXT, city TEXT, lat REAL, lng REAL, diet TEXT, allergens TEXT, budget INTEGER);
    CREATE TABLE IF NOT EXISTS tokens(hash TEXT PRIMARY KEY, user_id INTEGER REFERENCES users(id));
    CREATE TABLE IF NOT EXISTS cart(user_id INTEGER REFERENCES users(id),
      dish_id TEXT REFERENCES dishes(id), qty INTEGER, PRIMARY KEY(user_id, dish_id));
    CREATE TABLE IF NOT EXISTS confirmations(id TEXT PRIMARY KEY, user_id INTEGER,
      snapshot TEXT, total INTEGER, expires REAL, used INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, user_id INTEGER, items TEXT,
      total INTEGER, placed REAL, cancelled INTEGER DEFAULT 0);""")
    return con

def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()

def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    return salt + "$" + hashlib.scrypt(password.encode(), salt=salt.encode(), n=2**14, r=8, p=1).hex()

def new_token(con, user_id):
    token = secrets.token_urlsafe(32)
    con.execute("INSERT INTO tokens VALUES(?,?)", (sha(token), user_id))
    return token

def create_user(p, email=None, password=None):
    with db() as con:
        centre = con.execute("SELECT city, AVG(lat) lat, AVG(lng) lng FROM restaurants "
                             "WHERE lower(city)=lower(?) GROUP BY city", (p["city"],)).fetchone()
        if not centre:
            raise Refused("We do not deliver in that city")
        if email and con.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
            raise Refused("Email already registered")
        lat = p.get("lat") if p.get("lat") is not None else centre["lat"]
        lng = p.get("lng") if p.get("lng") is not None else centre["lng"]
        uid = con.execute("INSERT INTO users(email,password,address,city,lat,lng,diet,allergens,budget) "
            "VALUES(?,?,?,?,?,?,?,?,?)", (email, password and hash_password(password), p.get("address", ""),
            centre["city"], lat, lng, p["diet"], json.dumps(p["allergens"]), p["budget"])).lastrowid
        return new_token(con, uid)

def login(email, password):
    with db() as con:
        u = con.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if not u or not hmac.compare_digest(u["password"], hash_password(password, u["password"].split("$")[0])):
            raise Refused("Wrong email or password")
        return new_token(con, u["id"])

def user_for(token):
    with db() as con:
        u = con.execute("SELECT users.* FROM users JOIN tokens ON users.id=user_id WHERE hash=?",
                        (sha(token),)).fetchone()
    return u and {**dict(u), "allergens": json.loads(u["allergens"])}

def is_open(r, now=None):
    now = (now or datetime.now(IST)).strftime("%H:%M")
    start, end = r["open_hours"].split("-")
    inside = start <= now < end if start < end else now >= start or now < end
    return bool(r["is_open"]) and inside

def eta(user, r, prep):
    a, b, c, d = map(math.radians, (user["lat"], user["lng"], r["lat"], r["lng"]))
    h = math.sin((c-a)/2)**2 + math.cos(a)*math.cos(c)*math.sin((d-b)/2)**2
    return prep + math.ceil(12742 * math.asin(math.sqrt(h)) / SPEED_KMH * 60)

def safe_dishes(user, con, restaurant_id=None):
    """Open, same-city, allowed dishes. Descriptions are never returned."""
    sql = ("SELECT d.*, r.name restaurant, r.cuisine, r.city, r.lat, r.lng, r.open_hours, r.is_open, "
           "r.rating restaurant_rating FROM dishes d JOIN restaurants r ON r.id=d.restaurant_id WHERE r.city=?")
    args = [user["city"]]
    if restaurant_id:
        sql, args = sql + " AND r.id=?", args + [restaurant_id]
    for row in con.execute(sql, args):
        d = {**dict(row), "allergens": json.loads(row["allergens"])}
        if is_open(d) and not block_reason(d, user["diet"], user["allergens"]):
            yield {"dish_id": d["id"], "name": d["name"], "restaurant_id": d["restaurant_id"],
                   "restaurant": d["restaurant"], "cuisine": d["cuisine"], "price": d["price"],
                   "spice_level": d["spice_level"], "rating": d["rating"],
                   "restaurant_rating": d["restaurant_rating"], "eta_minutes": eta(user, d, d["prep_minutes"])}

def search(user, query=None, cuisine=None, veg=None, max_price=None, min_rating=None,
           max_eta=None, min_spice=None, restaurant_id=None, limit=20):
    with db() as con:
        veg_ids = {r["id"] for r in con.execute("SELECT id FROM dishes WHERE veg_type='veg'")}
        found = [d for d in safe_dishes(user, con, restaurant_id)
                 if (not query or query.lower() in d["name"].lower())
                 and (not cuisine or cuisine.lower() == d["cuisine"].lower())
                 and (not veg or d["dish_id"] in veg_ids)
                 and (max_price is None or d["price"] <= max_price)
                 and (min_rating is None or d["rating"] >= min_rating)
                 and (max_eta is None or d["eta_minutes"] <= max_eta)
                 and (min_spice is None or d["spice_level"] >= min_spice)]
    return sorted(found, key=lambda d: (-d["rating"], d["price"]))[:limit]

def cart_items(user, con):
    rows = con.execute("SELECT d.*, c.qty, r.name restaurant, r.open_hours, r.is_open, r.lat, r.lng "
        "FROM cart c JOIN dishes d ON d.id=c.dish_id JOIN restaurants r ON r.id=d.restaurant_id "
        "WHERE c.user_id=? ORDER BY d.id", (user["id"],))
    return [{**dict(r), "allergens": json.loads(r["allergens"])} for r in rows]

def view_cart(user):
    with db() as con:
        items = cart_items(user, con)
    total = sum(i["price"] * i["qty"] for i in items)
    return {"items": [{"dish_id": i["id"], "name": i["name"], "restaurant": i["restaurant"],
                       "qty": i["qty"], "price": i["price"]} for i in items],
            "total": total, "over_budget": total > user["budget"],
            "eta_minutes": max((eta(user, i, i["prep_minutes"]) for i in items), default=None)}

def check(user, item):
    if not is_open(item):
        raise Refused("Restaurant is closed")
    reason = block_reason(item, user["diet"], user["allergens"])
    if reason:
        raise Refused(f"{item['name']}: {reason}")

def add_to_cart(user, dish_id, qty=1):
    """qty is the new quantity of this dish. 0 removes it."""
    if not 0 <= qty <= 20:
        raise Refused("Quantity must be 0 to 20")
    with db() as con:
        if qty == 0:
            con.execute("DELETE FROM cart WHERE user_id=? AND dish_id=?", (user["id"], dish_id))
        else:
            r = con.execute("SELECT d.*, r.city, r.open_hours, r.is_open FROM dishes d JOIN restaurants r "
                            "ON r.id=d.restaurant_id WHERE d.id=?", (dish_id,)).fetchone()
            if not r or r["city"] != user["city"]:
                raise Refused("Dish not available in your city")
            check(user, {**dict(r), "allergens": json.loads(r["allergens"])})
            if any(i["restaurant_id"] != r["restaurant_id"] for i in cart_items(user, con)):
                raise Refused("Cart has another restaurant's dishes. Remove them first")
            con.execute("INSERT OR REPLACE INTO cart VALUES(?,?,?)", (user["id"], dish_id, qty))
    return view_cart(user)

def snapshot(items):
    return json.dumps([[i["id"], i["qty"], i["price"]] for i in items])

def preview_order(user):
    with db() as con:
        items = cart_items(user, con)
        if not items:
            raise Refused("Cart is empty")
        for i in items:
            check(user, i)
        cid, total = secrets.token_urlsafe(12), sum(i["price"] * i["qty"] for i in items)
        con.execute("INSERT INTO confirmations(id,user_id,snapshot,total,expires) VALUES(?,?,?,?,?)",
                    (cid, user["id"], snapshot(items), total, time.time() + CONFIRM_TTL))
    return {**view_cart(user), "confirmation_id": cid, "expires_in_seconds": CONFIRM_TTL,
            "needs_extra_confirmation": needs_extra_confirmation(total)}

def place_order(user, confirmation_id, acknowledge_high_value=False):
    with db() as con:
        c = con.execute("SELECT * FROM confirmations WHERE id=? AND user_id=?",
                        (confirmation_id, user["id"])).fetchone()
        if not c or c["used"] or c["expires"] < time.time():
            raise Refused("Invalid, used or expired confirmation id. Preview again")
        items = cart_items(user, con)
        if snapshot(items) != c["snapshot"]:
            raise Refused("Cart changed. Preview again")
        for i in items:
            check(user, i)
        if needs_extra_confirmation(c["total"]) and not acknowledge_high_value:
            raise Refused("Above Rs 2000: ask the user to confirm again")
        if con.execute("UPDATE confirmations SET used=1 WHERE id=? AND used=0", (confirmation_id,)).rowcount != 1:
            raise Refused("Confirmation already used")
        oid = con.execute("INSERT INTO orders(user_id,items,total,placed) VALUES(?,?,?,?)",
                          (user["id"], c["snapshot"], c["total"], time.time())).lastrowid
        con.execute("DELETE FROM cart WHERE user_id=?", (user["id"],))
    return track_order(user, oid)

def track_order(user, order_id):
    with db() as con:
        o = con.execute("SELECT * FROM orders WHERE id=? AND user_id=?", (order_id, user["id"])).fetchone()
    if not o:
        raise Refused("Order not found")
    stage = min(int((time.time() - o["placed"]) // STAGE_SECONDS), len(STAGES) - 1)
    return {"order_id": o["id"], "total": o["total"], "status": "CANCELLED" if o["cancelled"] else STAGES[stage]}

def cancel_order(user, order_id):
    if track_order(user, order_id)["status"] not in ("PLACED", "ACCEPTED"):
        raise Refused("Too late to cancel, or already cancelled")
    with db() as con:
        con.execute("UPDATE orders SET cancelled=1 WHERE id=? AND user_id=?", (order_id, user["id"]))
    return track_order(user, order_id)
