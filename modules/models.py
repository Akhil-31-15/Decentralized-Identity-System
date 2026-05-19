"""
modules/models.py
SQLAlchemy ORM models for the Identity Verification System.

Tables:
    User               - registered identities
    VerificationRecord - AI analysis results per user
    BlockRecord        - persisted blockchain blocks
"""

from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class User(db.Model):
    """Represents a registered identity in the system."""

    __tablename__ = "users"

    id          = db.Column(db.Integer, primary_key=True)
    name        = db.Column(db.String(128), nullable=False)
    id_number   = db.Column(db.String(64), unique=True, nullable=False)
    image_path  = db.Column(db.String(256), nullable=True)  # relative path under static/
    registered_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationship: one user → many verification attempts
    verifications = db.relationship(
        "VerificationRecord", backref="user", lazy=True, cascade="all, delete-orphan"
    )

    def to_dict(self):
        """Return a JSON-serialisable representation."""
        return {
            "id":           self.id,
            "name":         self.name,
            "id_number":    self.id_number,
            "image_path":   self.image_path,
            "registered_at": self.registered_at.isoformat(),
        }


class VerificationRecord(db.Model):
    """
    Stores the result of each AI verification pass.

    status choices: 'Verified' | 'Pending' | 'Flagged' | 'Rejected'
    risk_level    : 'Low'      | 'Medium'  | 'High'    | 'Critical'
    """

    __tablename__ = "verification_records"

    id               = db.Column(db.Integer, primary_key=True)
    user_id          = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    confidence_score = db.Column(db.Float, nullable=False, default=0.0)
    risk_level       = db.Column(db.String(16), nullable=False, default="High")
    status           = db.Column(db.String(16), nullable=False, default="Pending")
    identity_hash    = db.Column(db.String(64), nullable=False)
    blockchain_index = db.Column(db.Integer, nullable=True)  # linked block index
    timestamp        = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id":               self.id,
            "user_id":          self.user_id,
            "user_name":        self.user.name if self.user else "Unknown",
            "id_number":        self.user.id_number if self.user else "-",
            "confidence_score": round(self.confidence_score, 2),
            "risk_level":       self.risk_level,
            "status":           self.status,
            "identity_hash":    self.identity_hash,
            "blockchain_index": self.blockchain_index,
            "timestamp":        self.timestamp.isoformat(),
        }


class BlockRecord(db.Model):
    """
    Persists each blockchain Block to SQLite so the chain survives restarts.
    """

    __tablename__ = "block_records"

    id            = db.Column(db.Integer, primary_key=True)
    index         = db.Column(db.Integer, unique=True, nullable=False)
    timestamp     = db.Column(db.String(32), nullable=False)
    data          = db.Column(db.Text, nullable=False)          # JSON string of payload
    previous_hash = db.Column(db.String(64), nullable=False)
    block_hash    = db.Column(db.String(64), nullable=False)

    def to_dict(self):
        return {
            "index":         self.index,
            "timestamp":     self.timestamp,
            "data":          self.data,
            "previous_hash": self.previous_hash,
            "hash":          self.block_hash,
        }
