import json
from pathlib import Path
from app.db import connect

DATA = Path(__file__).resolve().parent.parent / "data"

def load(name):
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))

def seed():
    con = connect()
    with con:
        for table in ("restaurants", "dishes"):
            for row in load(table):
                if "allergens" in row:
                    row["allergens"] = json.dumps(row["allergens"])
                cols = ",".join(row)
                marks = ",".join("?" * len(row))
                con.execute(f"INSERT OR REPLACE INTO {table}({cols}) VALUES({marks})", list(row.values()))
    for table in ("restaurants", "dishes"):
        print(table, con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
    con.close()

if __name__ == "__main__":
    seed()
