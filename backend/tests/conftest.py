"""Test isolation: never read the developer's backend/.env.

That file holds real secrets and production-like values (COOKIE_SECURE=true, Supabase keys, a Resend key).
Loading it would make tests depend on, and possibly call, live services. Settings fall back to their
built-in development defaults instead; each test sets the values it needs.
"""
import os

# Must run before any `app` module is imported, because settings are cached on first use.
os.environ.setdefault("GITHUB_SYNC_HOURS", "0")

from app.core.config import Settings

Settings.model_config["env_file"] = None
