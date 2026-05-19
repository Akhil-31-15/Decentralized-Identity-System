"""
modules/services/ai_service.py

Lightweight AI verification pipeline:
  1. Duplicate detection       — checks if an ID number already exists
  2. Confidence score calculation — heuristic scoring (0–100)
  3. Risk level determination  — based on confidence thresholds
  4. Full verification run     — orchestrates the pipeline and persists results

This module intentionally avoids heavy ML frameworks to stay lightweight
and demo-friendly. The scoring logic simulates real AI behaviour with
deterministic + slight randomness to make scores realistic.
"""

import os
import re
import random
from datetime import datetime, timezone

from modules.models import db, User, VerificationRecord
from modules.services.hash_service import hash_identity
from modules.services.blockchain_service import blockchain
from config import Config


# ── Risk Thresholds ────────────────────────────────────────────────────────────
RISK_LEVELS = [
    (Config.CONFIDENCE_HIGH,   "Low",      "Verified"),
    (Config.CONFIDENCE_MEDIUM, "Medium",   "Verified"),
    (Config.CONFIDENCE_LOW,    "High",     "Flagged"),
    (0,                        "Critical", "Rejected"),
]


def detect_duplicate(id_number: str, exclude_user_id: int = None) -> bool:
    """
    Check whether an ID number already exists in the database.

    Args:
        id_number:       The ID string to check.
        exclude_user_id: Skip this user ID (useful when re-verifying an existing user).

    Returns:
        True if a duplicate exists, False otherwise.
    """
    query = User.query.filter_by(id_number=id_number.strip())
    if exclude_user_id:
        query = query.filter(User.id != exclude_user_id)
    return query.first() is not None


def _score_name(name: str) -> float:
    """Award up to 20 points for a plausible full name."""
    name = name.strip()
    if not name:
        return 0.0
    parts = name.split()
    score = min(len(parts), 3) * 6.0          # up to 18 pts for 3+ word name
    if re.search(r"[^a-zA-Z\s\-\']", name):  # penalise non-alpha chars
        score -= 10
    return max(score, 0)


def _score_id_number(id_number: str) -> float:
    """Award up to 30 points for a well-formed ID number."""
    id_number = id_number.strip()
    if not id_number:
        return 0.0
    score = 0.0
    # Reward length between 6 and 20
    length = len(id_number)
    if 6 <= length <= 20:
        score += 20.0
    elif length > 0:
        score += 8.0
    # Reward alphanumeric pattern (real IDs typically mix letters & digits)
    if re.search(r"[A-Za-z]", id_number) and re.search(r"[0-9]", id_number):
        score += 10.0
    elif re.fullmatch(r"[0-9]+", id_number):
        score += 5.0
    return min(score, 30.0)


def _score_image(image_path: str) -> float:
    """Award up to 35 points for a valid uploaded image."""
    if not image_path:
        return 0.0

    full_path = os.path.join(Config.BASE_DIR, "static", image_path.lstrip("/"))
    if not os.path.exists(full_path):
        # File referenced but not found → partial credit
        return 10.0

    file_size = os.path.getsize(full_path)
    if file_size < 1024:           # < 1 KB — likely a placeholder
        return 12.0
    elif file_size < 100 * 1024:   # < 100 KB
        return 22.0
    else:                          # ≥ 100 KB — proper image
        return 35.0


def calculate_confidence_score(
    name: str, id_number: str, image_path: str, is_duplicate: bool
) -> float:
    """
    Compute a composite confidence score (0–100) for an identity submission.

    Scoring breakdown:
        Name quality        : 0–20 pts
        ID number quality   : 0–30 pts
        Image quality       : 0–35 pts
        Slight randomness   : ±7 pts  (simulates ML variance)
        Duplicate penalty   : −40 pts

    Args:
        name:         Registrant's full name.
        id_number:    Government ID string.
        image_path:   Relative or absolute path to uploaded image.
        is_duplicate: Whether the ID already exists in the system.

    Returns:
        Float in the range [0.0, 100.0].
    """
    base  = _score_name(name) + _score_id_number(id_number) + _score_image(image_path)
    noise = random.uniform(-7, 7)            # simulated ML variance
    score = base + noise

    if is_duplicate:
        score -= 40                          # heavy penalty for duplicate IDs

    return round(max(0.0, min(100.0, score)), 2)


def determine_risk_and_status(score: float, is_duplicate: bool):
    """
    Map a confidence score to a (risk_level, status) pair.

    Args:
        score:        Confidence score 0–100.
        is_duplicate: Override to Rejected if True.

    Returns:
        Tuple (risk_level: str, status: str)
    """
    if is_duplicate:
        return "Critical", "Rejected"

    for threshold, risk, status in RISK_LEVELS:
        if score >= threshold:
            return risk, status

    return "Critical", "Rejected"


def run_verification(user_id: int) -> dict:
    """
    Orchestrate the full AI verification pipeline for a given user.

    Steps:
        1. Load user from DB.
        2. Detect duplicate ID numbers.
        3. Calculate confidence score.
        4. Determine risk level + status.
        5. Hash identity data (SHA-256).
        6. Append block to the blockchain.
        7. Persist VerificationRecord to DB.

    Args:
        user_id: Primary key of the User to verify.

    Returns:
        Dict summary of the verification result.

    Raises:
        ValueError: If the user is not found.
    """
    from modules.services import blockchain_service as bc_svc
    from modules.models import BlockRecord

    user = User.query.get(user_id)
    if not user:
        raise ValueError(f"User with id={user_id} not found.")

    timestamp_str = datetime.now(timezone.utc).isoformat()

    # Step 1: Duplicate detection
    is_dup = detect_duplicate(user.id_number, exclude_user_id=user.id)

    # Step 2 & 3: Score + Risk
    score              = calculate_confidence_score(user.name, user.id_number, user.image_path, is_dup)
    risk_level, status = determine_risk_and_status(score, is_dup)

    # Step 4: Identity hash
    identity_hash = hash_identity(user.name, user.id_number, timestamp_str)

    # Step 5: Blockchain entry
    block_data = {
        "user_id":       user.id,
        "user_name":     user.name,
        "id_number":     user.id_number,
        "identity_hash": identity_hash,
        "status":        status,
        "risk_level":    risk_level,
        "verified_at":   timestamp_str,
    }
    block_index = bc_svc.blockchain.add_block(block_data)

    # Persist block to DB
    new_block_rec = BlockRecord(
        index=block_index,
        timestamp=timestamp_str,
        data=__import__("json").dumps(block_data),
        previous_hash=bc_svc.blockchain.get_block(block_index)["previous_hash"],
        block_hash=bc_svc.blockchain.get_block(block_index)["hash"],
    )
    db.session.add(new_block_rec)

    # Step 6: Persist verification record
    record = VerificationRecord(
        user_id=user.id,
        confidence_score=score,
        risk_level=risk_level,
        status=status,
        identity_hash=identity_hash,
        blockchain_index=block_index,
        timestamp=datetime.now(timezone.utc),
    )
    db.session.add(record)
    db.session.commit()

    return {
        "user_id":          user.id,
        "name":             user.name,
        "confidence_score": score,
        "risk_level":       risk_level,
        "status":           status,
        "identity_hash":    identity_hash,
        "blockchain_index": block_index,
        "is_duplicate":     is_dup,
    }
