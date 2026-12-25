import json, sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "twiggy.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS restaurants(
  id TEXT PRIMARY KEY, name TEXT, city TEXT, cuisine TEXT, description TEXT,
  lat REAL, lng REAL, rating REAL, open_hours TEXT, is_open INTEGER, price_band INTEGER);
CREATE TABLE IF NOT EXISTS dishes(
  id TEXT PRIMARY KEY, restaurant_id TEXT REFERENCES restaurants(id), name TEXT,
  veg_type TEXT, jain_friendly INTEGER, spice_level INTEGER, allergens TEXT,
  price INTEGER, prep_minutes INTEGER, rating REAL);
"""

def connect(path=DB_PATH):
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SCHEMA)
    return con
