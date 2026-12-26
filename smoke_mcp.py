"""Start the server first, then: python smoke_mcp.py"""
import asyncio, httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

BASE = "http://127.0.0.1:8000"

async def main():
    profile = {"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500}
    token = httpx.post(BASE + "/api/eval/token", json=profile).json()["token"]
    print("no token ->", httpx.post(BASE + "/mcp", json={}).status_code)
    async with streamablehttp_client(BASE + "/mcp", headers={"Authorization": "Bearer " + token}) as (r, w, _):
        async with ClientSession(r, w) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            print("tools:", len(tools), [t.name for t in tools])
            print("output schemas:", sum(t.outputSchema is not None for t in tools))
            found = await session.call_tool("search_restaurants", {"max_price": 300})
            results = found.structuredContent["result"]
            print("restaurants open now:", len(results))
            bad = await session.call_tool("place_order", {"confirmation_id": "fake"})
            print("fake id refused:", bad.isError)
            if results:
                await session.call_tool("add_to_cart", {"dish_id": results[0]["dishes"][0]["dish_id"]})
                p = (await session.call_tool("preview_order", {})).structuredContent
                o = await session.call_tool("place_order", {"confirmation_id": p["confirmation_id"]})
                print("order:", o.structuredContent)

asyncio.run(main())
