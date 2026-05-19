"""
config.py - Central configuration constants for the Identity Verification System.
Keeps all settings in one place to avoid scattered magic values.
"""

import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # ── Flask ──────────────────────────────────────────────────────────────────
    SECRET_KEY = os.environ.get("SECRET_KEY", "diivs-super-secret-2024-key")
    DEBUG = True

    # ── Database ───────────────────────────────────────────────────────────────
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{os.path.join(BASE_DIR, 'identity.db')}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # ── File Uploads ───────────────────────────────────────────────────────────
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB

    # ── AI Thresholds ──────────────────────────────────────────────────────────
    CONFIDENCE_HIGH    = 80   # >= 80  → Low risk
    CONFIDENCE_MEDIUM  = 60   # >= 60  → Medium risk
    CONFIDENCE_LOW     = 40   # >= 40  → High risk
    # < 40               → Critical risk

    # ── Blockchain ─────────────────────────────────────────────────────────────
    GENESIS_PREVIOUS_HASH = "0" * 64   # Genesis block's previous hash
