"""ASGI entry point: `uvicorn mashup.server:app`."""

from .api import create_app

app = create_app()
