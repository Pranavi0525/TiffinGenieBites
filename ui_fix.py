"""Keeps the cart on screen, shows Add feedback, stops markdown tables. Safe to run twice."""
from pathlib import Path

def patch(file, old, new):
    p = Path(file)
    code = p.read_text(encoding="utf-8")
    if new in code:
        print("skip, already applied")
    elif old in code:
        p.write_text(code.replace(old, new, 1), encoding="utf-8")
        print("applied")
    else:
        print("NOT FOUND:", old)

page = "app/static/index.html"
patch(page, "grid-template-columns:65fr 35fr}", "grid-template-columns:minmax(0,65fr) minmax(0,35fr)}")
patch(page, "flex-direction:column;min-height:0}", "flex-direction:column;min-height:0;min-width:0}")
patch(page, "main{grid-template-columns:1fr;", "main{grid-template-columns:minmax(0,1fr);")
patch(page, "async function setQty(id,q){try{await api('/api/cart',{dish_id:id,qty:q});await cart()}catch(e){say(e.message,'bot')}}",
      "async function setQty(id,q){try{await api('/api/cart',{dish_id:id,qty:q});await cart();return true}catch(e){say(e.message,'bot');return false}}")
patch(page, "btn('+ Add',()=>setQty(d.dish_id,1),'',c)}",
      "const a=btn('+ Add',async()=>{if(await setQty(d.dish_id,1))a.textContent='Added ✓'},'',c)}")
patch("app/genie.py", "To swap a dish,", "Reply in plain short sentences: no markdown or tables. The page already shows dish cards.\nTo swap a dish,")
