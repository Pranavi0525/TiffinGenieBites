"""Lets the model send null for optional tool inputs. Safe to run twice."""
from pathlib import Path

path = Path("app/genie.py")
code = path.read_text(encoding="utf-8")

edits = [
    ('def llm():',
     '''def loosen(schema):
    """Optional inputs may be null: Groq rejects the whole reply otherwise."""
    need = schema.get("required", [])
    props = {k: {**v, "type": [v["type"], "null"]} if k not in need and isinstance(v.get("type"), str) else v
             for k, v in schema.get("properties", {}).items()}
    return {**schema, "properties": props}

def llm():'''),
    ('"parameters": t.inputSchema}}', '"parameters": loosen(t.inputSchema)}}'),
    ('args = json.loads(c.function.arguments or "{}")\n',
     'args = json.loads(c.function.arguments or "{}")\n'
     '                args = {k: v for k, v in args.items() if v is not None}\n'),
]

for old, new in edits:
    if new in code:
        print("skip, already applied")
    elif old in code:
        code = code.replace(old, new, 1)
        print("applied")
    else:
        print("NOT FOUND:", old)

path.write_text(code, encoding="utf-8")
