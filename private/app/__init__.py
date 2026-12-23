"""
Application factory for the Johnson family private home dashboard.

Flask chosen over FastAPI for:
- Simple template rendering (Jinja2 built-in)
- Lighter dependency footprint for a small private app
- Easier middleware model (before_request) for auth
- Straightforward deployment on OnRender with gunicorn

Auth model:
- Tailscale-only access (CGNAT range 100.64.0.0/10 or configurable CIDR list)
- AUTH_ENABLED=false bypasses auth in local dev
- AUTH_BYPASS_CIDRS: CIDRs that bypass auth check even when auth is enabled
  (defaults to localhost so you can develop from home without toggling the flag)
"""

import os

from flask import Flask

from app.auth import TailscaleAuth
from app.routes import fmt_money, main as main_bp


def create_app() -> Flask:
    app = Flask(__name__, static_folder="static", template_folder="templates")
    app.jinja_env.filters["money"] = fmt_money

    # Load config from environment
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-me")
    auth_enabled = os.environ.get("AUTH_ENABLED", "true").lower() not in ("false", "0", "no", "off")
    allowed_cidrs_raw = os.environ.get("ALLOWED_CIDRS", "100.64.0.0/10")
    bypass_cidrs_raw = os.environ.get("AUTH_BYPASS_CIDRS", "127.0.0.0/8,::1/128")

    auth = TailscaleAuth(
        enabled=auth_enabled,
        allowed_cidrs=[c.strip() for c in allowed_cidrs_raw.split(",") if c.strip()],
        bypass_cidrs=[c.strip() for c in bypass_cidrs_raw.split(",") if c.strip()],
    )

    app.before_request(auth.middleware)

    app.register_blueprint(main_bp)

    return app


# For `flask --app app run` or `gunicorn app.main:app`
app = create_app()