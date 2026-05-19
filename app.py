"""
app.py — Flask application entry point.

Creates the app, registers blueprints, initialises the database,
and starts the development server.
"""

import os
from flask import Flask

from config import Config
from modules.models import db
from modules.database import init_db
from modules.routes.api import api_bp
from modules.routes.views import views_bp


def create_app() -> Flask:
    """
    Application factory.

    Returns:
        Configured Flask application instance.
    """
    app = Flask(__name__)
    app.config.from_object(Config)

    # Ensure upload folder exists
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # Initialise SQLAlchemy
    db.init_app(app)

    # Register blueprints
    app.register_blueprint(views_bp)
    app.register_blueprint(api_bp)

    return app


# ── Create and initialise the app ──────────────────────────────────────────────
app = create_app()
init_db(app)   # create tables + seed demo data + restore blockchain


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("  Decentralized Intelligent Identity Verification System")
    print("  Running at: http://127.0.0.1:5000")
    print("=" * 60 + "\n")
    app.run(debug=True, host="0.0.0.0", port=5000)
