"""
modules/services/hash_service.py
Utility for generating SHA-256 identity fingerprints.

The hash binds name + id_number + timestamp together so each record
is uniquely identifiable and tamper-evident on the blockchain.
"""

import hashlib


def hash_identity(name: str, id_number: str, timestamp: str) -> str:
    """
    Produce a SHA-256 hex digest from the core identity fields.

    Args:
        name:       Full name of the registrant.
        id_number:  Government-issued ID number string.
        timestamp:  ISO-format timestamp of registration.

    Returns:
        64-character lowercase hex string (SHA-256 digest).
    """
    raw = f"{name.strip().lower()}|{id_number.strip()}|{timestamp}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
