"""Compatibility entrypoint for existing run commands.

Preferred ASGI target going forward: app.main:app
"""

from app.main import app

