"""Run this: REST API and MCP server (/mcp) together."""
from contextlib import asynccontextmanager
from fastapi.responses import JSONResponse
from app import services as s
from app.api import app
from app.mcp_server import mcp

mcp_app = mcp.streamable_http_app()

@asynccontextmanager
async def lifespan(_):
    async with mcp.session_manager.run():
        yield

app.router.lifespan_context = lifespan

@app.middleware("http")
async def require_token(request, call_next):
    if request.url.path.startswith("/mcp"):
        header = request.headers.get("authorization", "")
        if not header.startswith("Bearer ") or not s.user_for(header[7:]):
            return JSONResponse({"error": "Invalid token"}, status_code=401)
    return await call_next(request)

app.mount("/", mcp_app)
