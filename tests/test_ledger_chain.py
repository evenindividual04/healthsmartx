"""Tests for ledger hash chain verification."""

import pytest

from app.ledger.verifier import ChainVerificationError, verify_ledger_chain
from app.ledger.writer import write_ledger_event


class TestLedgerChain:
    """Tests for ledger chain integrity."""

    def test_empty_ledger_is_valid(self, test_db):
        """Empty ledger passes verification."""
        is_valid, count = verify_ledger_chain(test_db)
        
        assert is_valid is True
        assert count == 0

    def test_single_entry_chain(self, test_db):
        """Single entry ledger is valid."""
        write_ledger_event(
            test_db,
            event_type="TEST_EVENT",
            payload={"key": "value"},
            actor_id="test-actor",
        )

        is_valid, count = verify_ledger_chain(test_db)
        
        assert is_valid is True
        assert count == 1

    def test_multiple_entries_chain(self, test_db):
        """Multiple entries are properly chained."""
        for i in range(5):
            write_ledger_event(
                test_db,
                event_type=f"EVENT_{i}",
                payload={"index": i},
                actor_id="test-actor",
            )

        is_valid, count = verify_ledger_chain(test_db)
        
        assert is_valid is True
        assert count == 5

    def test_first_entry_has_no_previous(self, test_db):
        """Genesis entry has null previous hash."""
        event = write_ledger_event(
            test_db,
            event_type="GENESIS",
            payload={"first": True},
        )

        assert event.previous_hash is None

    def test_subsequent_entries_link_correctly(self, test_db):
        """Each entry links to previous block hash."""
        event1 = write_ledger_event(
            test_db,
            event_type="EVENT_1",
            payload={"n": 1},
        )
        event2 = write_ledger_event(
            test_db,
            event_type="EVENT_2",
            payload={"n": 2},
        )

        assert event2.previous_hash == event1.block_hash
