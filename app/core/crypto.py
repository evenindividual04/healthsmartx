"""Cryptographic utilities for hashing and verification."""

import hashlib
import json
from typing import Any


def hash_payload(payload: dict[str, Any]) -> str:
    """
    Compute SHA-256 hash of a JSON payload.

    The payload is serialized deterministically (sorted keys, no extra whitespace)
    to ensure consistent hashing across invocations.
    """
    serialized = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def compute_block_hash(
    previous_hash: str | None,
    payload_hash: str,
    timestamp: str,
) -> str:
    """
    Compute the block hash for a ledger entry.

    Block hash is derived from:
    - Previous block hash (or empty string for genesis)
    - Payload hash
    - Timestamp

    This creates a verifiable hash chain.
    """
    previous = previous_hash or ""
    data = f"{previous}{payload_hash}{timestamp}"
    return hashlib.sha256(data.encode("utf-8")).hexdigest()
