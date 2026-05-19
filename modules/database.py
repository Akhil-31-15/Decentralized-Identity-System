"""
modules/database.py

Database initialisation and demo data seeding.
Call `init_db(app)` once at application startup.
"""

import json
import random
from datetime import datetime, timedelta, timezone

from modules.models import db, User, VerificationRecord, BlockRecord
from modules.services.hash_service import hash_identity
from modules.services import blockchain_service as bc_svc


# ── Demo seed data ──────────────────────────────────────────────────────────────
SEED_USERS = [
    # (name,              id_number,    confidence, risk_level, status)
    ("Alexandra Chen",    "AX-774821",  92.5,  "Low",      "Verified"),
    ("Marcus Johnson",    "MJ-332290",  78.3,  "Medium",   "Verified"),
    ("Priya Sharma",      "PS-119042",  85.6,  "Low",      "Verified"),
    ("Diego Ramirez",     "DR-558813",  55.1,  "Medium",   "Pending"),
    ("Yuki Tanaka",       "YT-002314",  38.7,  "High",     "Flagged"),
    ("Viktor Petrov",     "VP-991100",  18.2,  "Critical", "Rejected"),
]


def _seed_user(
    name: str,
    id_number: str,
    confidence: float,
    risk_level: str,
    status: str,
    days_ago: int,
):
    """Create one user + verification record + blockchain block in the DB."""
    # Offset timestamp for realistic spread
    ts = datetime.now(timezone.utc) - timedelta(days=days_ago, hours=random.randint(0, 12))
    ts_str = ts.isoformat()

    user = User(name=name, id_number=id_number, image_path=None, registered_at=ts)
    db.session.add(user)
    db.session.flush()  # get user.id without full commit

    identity_hash = hash_identity(name, id_number, ts_str)

    block_data = {
        "user_id":       user.id,
        "user_name":     name,
        "id_number":     id_number,
        "identity_hash": identity_hash,
        "status":        status,
        "risk_level":    risk_level,
        "verified_at":   ts_str,
    }
    block_index = bc_svc.blockchain.add_block(block_data)
    added_block = bc_svc.blockchain.get_block(block_index)

    block_rec = BlockRecord(
        index=block_index,
        timestamp=ts_str,
        data=json.dumps(block_data),
        previous_hash=added_block["previous_hash"],
        block_hash=added_block["hash"],
    )
    db.session.add(block_rec)

    record = VerificationRecord(
        user_id=user.id,
        confidence_score=confidence,
        risk_level=risk_level,
        status=status,
        identity_hash=identity_hash,
        blockchain_index=block_index,
        timestamp=ts,
    )
    db.session.add(record)


def seed_demo_data():
    """Insert demo records only if the DB is empty."""
    if User.query.count() > 0:
        return  # Already seeded; skip

    for i, (name, id_num, conf, risk, status) in enumerate(SEED_USERS):
        _seed_user(name, id_num, conf, risk, status, days_ago=i + 1)

    db.session.commit()
    print("[DB] Demo data seeded successfully.")


def init_db(app):
    """
    Initialise the database and reload the blockchain from persisted blocks.

    Args:
        app: The Flask application instance.
    """
    with app.app_context():
        db.create_all()

        # Reload chain from DB if blocks already exist
        existing_blocks = BlockRecord.query.order_by(BlockRecord.index.asc()).all()
        if existing_blocks:
            bc_svc.blockchain.load_from_records(existing_blocks)
            print(f"[Blockchain] Restored {len(existing_blocks)} blocks from database.")
        else:
            print("[Blockchain] Starting fresh chain.")

        seed_demo_data()
