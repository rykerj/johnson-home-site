"""
Entrypoint: start the app in development mode.

Usage (from private/):
    source .venv/bin/activate
    python -m app.main

Or with Flask CLI:
    flask --app app.main run --debug

Or with gunicorn (production):
    gunicorn app:app

For dev mode (skip auth):
    AUTH_ENABLED=false python -m app.main
"""

from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)