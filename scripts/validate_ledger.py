#!/usr/bin/env python3
"""
Ledger Chain Validation Script

Verifies the integrity of the append-only audit ledger by:
1. Checking hash chain continuity
2. Verifying payload hashes
3. Detecting any tampering

Usage:
    python scripts/validate_ledger.py

Exit codes:
    0 - Ledger is valid
    1 - Ledger verification failed (tampering detected)
    2 - Database error
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.db.models import Base, LedgerEvent
from app.ledger.verifier import ChainVerificationError, verify_ledger_chain


def main():
    """Run ledger validation and print results."""
    print("=" * 60)
    print("  LEDGER CHAIN VALIDATION")
    print("=" * 60)
    print()

    # Connect to database
    try:
        engine = create_engine(
            settings.database_url,
            connect_args=(
                {"check_same_thread": False}
                if settings.database_url.startswith("sqlite")
                else {}
            ),
        )
        SessionLocal = sessionmaker(bind=engine)
        db = SessionLocal()
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        sys.exit(2)

    # Get ledger stats
    try:
        total_events = db.query(func.count(LedgerEvent.event_id)).scalar()
        
        if total_events == 0:
            print("📋 Status: EMPTY LEDGER")
            print("   No events to verify.")
            print()
            print("=" * 60)
            db.close()
            sys.exit(0)

        # Get first and last events
        first_event = db.query(LedgerEvent).order_by(LedgerEvent.timestamp.asc()).first()
        last_event = db.query(LedgerEvent).order_by(LedgerEvent.timestamp.desc()).first()

        print(f"📊 Ledger Statistics:")
        print(f"   Total events:     {total_events}")
        print(f"   First event:      {first_event.timestamp.isoformat()}")
        print(f"   Last event:       {last_event.timestamp.isoformat()}")
        print(f"   Last block hash:  {last_event.block_hash[:16]}...")
        print()

        # Event type breakdown
        event_types = (
            db.query(LedgerEvent.event_type, func.count(LedgerEvent.event_id))
            .group_by(LedgerEvent.event_type)
            .all()
        )
        print("📋 Event Types:")
        for event_type, count in event_types:
            print(f"   {event_type}: {count}")
        print()

    except Exception as e:
        print(f"❌ Error reading ledger stats: {e}")
        db.close()
        sys.exit(2)

    # Verify chain
    print("🔍 Verifying hash chain...")
    print()

    try:
        is_valid, entries_verified = verify_ledger_chain(db)
        
        print("=" * 60)
        print("  ✅ VERIFICATION PASSED")
        print("=" * 60)
        print()
        print(f"   Entries verified: {entries_verified}")
        print(f"   Chain integrity:  VALID")
        print(f"   Tampering:        NOT DETECTED")
        print()
        
        db.close()
        sys.exit(0)

    except ChainVerificationError as e:
        print("=" * 60)
        print("  ❌ VERIFICATION FAILED")
        print("=" * 60)
        print()
        print(f"   Failed at event:  {e.event_id}")
        print(f"   Reason:           {e.reason}")
        print()
        print("   ⚠️  TAMPERING DETECTED - INVESTIGATE IMMEDIATELY")
        print()
        
        db.close()
        sys.exit(1)

    except Exception as e:
        print(f"❌ Verification error: {e}")
        db.close()
        sys.exit(2)


if __name__ == "__main__":
    main()
