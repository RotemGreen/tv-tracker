"""Entry point for Vercel: it looks for a FastAPI instance named "app" in app.py at the project root.
My real app lives in backend/app/main.py; this file just exposes it here."""
from backend.app.main import app