"""Hash computation for ledger entries."""

from typing import Any

from app.core.crypto import compute_block_hash, hash_payload


def compute_entry_hashes(
    payload: dict[str, Any],
    timestamp: str,
    previous_hash: str | None,
) -> tuple[str, str]:
    """
    Compute both payload hash and block hash for a ledger entry.

    Returns:
        Tuple of (payload_hash, block_hash)
    """
    payload_hash = hash_payload(payload)
    block_hash = compute_block_hash(previous_hash, payload_hash, timestamp)
    return payload_hash, block_hash
