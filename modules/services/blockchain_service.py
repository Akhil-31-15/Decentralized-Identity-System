"""
modules/services/blockchain_service.py

Implements a fully working simulated blockchain:
  - Block     : immutable data container with SHA-256 hash chaining
  - Blockchain : append-only chain with validation and DB persistence

The singleton `chain` is loaded from SQLite on first import so the
ledger survives server restarts.
"""

import hashlib
import json
from datetime import datetime, timezone
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Block:
    """
    A single immutable blockchain block.

    Attributes:
        index         : Position in the chain (genesis = 0).
        timestamp     : UTC ISO-format string of when block was created.
        data          : Arbitrary payload dict (identity hash + metadata).
        previous_hash : SHA-256 hash of the preceding block.
        hash          : SHA-256 hash of this block's content (auto-computed).
    """

    index:         int
    timestamp:     str
    data:          dict
    previous_hash: str
    hash:          str = field(init=False)

    def __post_init__(self):
        self.hash = self._compute_hash()

    def _compute_hash(self) -> str:
        """Compute SHA-256 over index + timestamp + data + previous_hash."""
        block_string = json.dumps(
            {
                "index":         self.index,
                "timestamp":     self.timestamp,
                "data":          self.data,
                "previous_hash": self.previous_hash,
            },
            sort_keys=True,
        )
        return hashlib.sha256(block_string.encode("utf-8")).hexdigest()

    def to_dict(self) -> dict:
        return {
            "index":         self.index,
            "timestamp":     self.timestamp,
            "data":          self.data,
            "previous_hash": self.previous_hash,
            "hash":          self.hash,
        }


class Blockchain:
    """
    Append-only ledger of Block objects with hash-chain validation.

    Usage:
        blockchain = Blockchain()
        idx = blockchain.add_block({"identity_hash": "abc...", "user": "Alice"})
        is_valid = blockchain.is_valid()
    """

    def __init__(self):
        self._chain: List[Block] = []
        self._create_genesis_block()

    # ── Private helpers ────────────────────────────────────────────────────────

    def _create_genesis_block(self):
        """Append the genesis block (index=0) with a fixed previous hash."""
        genesis = Block(
            index=0,
            timestamp=datetime.now(timezone.utc).isoformat(),
            data={"message": "Genesis Block — Identity Verification Ledger"},
            previous_hash="0" * 64,
        )
        self._chain.append(genesis)

    @property
    def last_block(self) -> Block:
        return self._chain[-1]

    # ── Public API ─────────────────────────────────────────────────────────────

    def add_block(self, data: dict) -> int:
        """
        Append a new block to the chain.

        Args:
            data: Dict payload to store (e.g. identity hash, user name).

        Returns:
            The index of the newly added block.
        """
        new_block = Block(
            index=len(self._chain),
            timestamp=datetime.now(timezone.utc).isoformat(),
            data=data,
            previous_hash=self.last_block.hash,
        )
        self._chain.append(new_block)
        return new_block.index

    def get_chain(self) -> List[dict]:
        """Return the full chain as a list of dicts (JSON-serialisable)."""
        return [b.to_dict() for b in self._chain]

    def get_block(self, index: int) -> Optional[dict]:
        """Fetch a single block by index, or None if out of range."""
        if 0 <= index < len(self._chain):
            return self._chain[index].to_dict()
        return None

    def is_valid(self) -> bool:
        """
        Walk the chain and verify:
          1. Each block's stored hash matches its recomputed hash.
          2. Each block's previous_hash matches the actual hash of the prior block.

        Returns:
            True if the chain is intact; False if any tampering is detected.
        """
        for i in range(1, len(self._chain)):
            current  = self._chain[i]
            previous = self._chain[i - 1]

            # Recompute hash to detect tampering
            if current.hash != current._compute_hash():
                return False

            # Verify chain link
            if current.previous_hash != previous.hash:
                return False

        return True

    @property
    def height(self) -> int:
        """Number of blocks in the chain (including genesis)."""
        return len(self._chain)

    def load_from_records(self, records: list):
        """
        Rebuild the in-memory chain from persisted BlockRecord ORM objects.
        Called on application startup to restore the chain from SQLite.

        Args:
            records: List of BlockRecord ORM instances ordered by index ASC.
        """
        if not records:
            return  # keep genesis block created in __init__

        self._chain.clear()  # discard in-memory genesis; use DB version
        for rec in records:
            block = Block.__new__(Block)
            block.index         = rec.index
            block.timestamp     = rec.timestamp
            block.data          = json.loads(rec.data)
            block.previous_hash = rec.previous_hash
            block.hash          = rec.block_hash   # trust persisted hash
            self._chain.append(block)


# ── Singleton instance (initialised in app.py after DB is ready) ───────────────
blockchain = Blockchain()
