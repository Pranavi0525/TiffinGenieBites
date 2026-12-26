"""Run this: python -m uvicorn app.server:app"""
from dotenv import load_dotenv
load_dotenv()
from app import genie          # noqa: E402  (page and chat routes must be added first)
from app.main import app       # noqa: E402  (then REST + MCP)
