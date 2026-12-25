"""Vercel entrypoint. Setup/migrations are explicit CLI operations, never requests."""
import os
from app.core.cloud_environment import vercel_environment

os.environ.update(vercel_environment(os.environ))

from app.main import app  # noqa: E402,F401
