"""Sends tool data and the profile to the new page. Safe to run twice."""
from pathlib import Path
p = Path("app/genie.py")
code = p.read_text(encoding="utf-8")
for old, new in [
    ('"ok": not r.isError, "text": text})', '"ok": not r.isError, "text": text, "data": data})'),
    ('@app.get("/")\ndef page():', '@app.get("/genie/me")\ndef profile(c=Depends(bearer)):\n    from app.api import me\n    u = me(c)\n    return {k: u[k] for k in ("city", "diet", "allergens", "budget")}\n\n@app.get("/")\ndef page():'),
]:
    if new in code:
        print("skip, already applied")
    elif old in code:
        code = code.replace(old, new, 1)
        print("applied")
    else:
        print("NOT FOUND:", old)
p.write_text(code, encoding="utf-8")
