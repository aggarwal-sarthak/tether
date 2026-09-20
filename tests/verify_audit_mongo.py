"""
Verifies the audit store against the real MongoDB.

Touches ONLY the new `audit` collection, and only rows under a sentinel
guild_id that cannot collide with a real Discord snowflake (negative). Every
row it writes is deleted before it exits, and it asserts the collection is left
exactly as it was found.
"""

import asyncio
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config.env import AUDIT_COLLECTION, AUDIT_RETENTION_SECONDS, DB_NAME, MONGO_URI  # noqa: E402
from src.core.mongo import Mongo  # noqa: E402
from src.core.storage import audit  # noqa: E402

SENTINEL = -999  # never a real guild id


class BotStub:
    def __init__(self, mongo):
        self.mongo = mongo


async def main():
    mongo = Mongo(MONGO_URI, DB_NAME)
    bot = BotStub(mongo)
    col = mongo.collection(AUDIT_COLLECTION)

    print(f"database : {DB_NAME}")
    print(f"collection: {AUDIT_COLLECTION}")

    existing_total = await col.count_documents({})
    existing_sentinel = await col.count_documents({"guild_id": SENTINEL})
    print(f"rows already present: {existing_total} (sentinel: {existing_sentinel})")
    assert existing_sentinel == 0, "sentinel rows already present - aborting"

    # --- indexes on real Mongo -------------------------------------------
    await audit.ensure_audit_indexes(bot)
    info = await col.index_information()
    print("indexes:", {k: v.get("key") for k, v in info.items()})
    assert "at_ttl" in info, info
    assert info["at_ttl"].get("expireAfterSeconds") == AUDIT_RETENTION_SECONDS, info["at_ttl"]
    assert any(v.get("key") == [("guild_id", 1), ("_id", -1)] for v in info.values()), info
    print(f"TTL confirmed: {AUDIT_RETENTION_SECONDS}s ({AUDIT_RETENTION_SECONDS // 86400} days)")

    # --- writes -----------------------------------------------------------
    for i in range(7):
        await audit.record_audit(
            bot, SENTINEL,
            setting="prefix" if i == 0 else "modules",
            action="changed the prefix" if i == 0 else "disabled",
            detail="" if i == 0 else f"/cmd{i}",
            actor_id=7, actor_name="verify",
            before="!" if i == 0 else None,
            after="?" if i == 0 else None,
            source="discord" if i % 2 else "dashboard",
        )
    written = await col.count_documents({"guild_id": SENTINEL})
    assert written == 7, written
    print(f"wrote {written} rows")

    # --- read back, real driver, real ObjectId ordering -------------------
    p1, c1 = await audit.get_audit_entries(bot, SENTINEL, limit=3)
    assert len(p1) == 3 and c1, (len(p1), c1)
    p2, c2 = await audit.get_audit_entries(bot, SENTINEL, limit=3, cursor=c1)
    assert len(p2) == 3 and c2, (len(p2), c2)
    p3, c3 = await audit.get_audit_entries(bot, SENTINEL, limit=3, cursor=c2)
    assert len(p3) == 1 and c3 is None, (len(p3), c3)

    ids = [d["_id"] for d in p1 + p2 + p3]
    assert len(set(ids)) == 7, "pages overlapped or skipped"
    assert ids == sorted(ids, reverse=True), "not newest-first"
    print("pagination over 3 pages: 3 + 3 + 1, no overlap, correct order")

    # Timestamps survive the round trip and are usable by the serialiser.
    at = p1[0]["at"]
    print(f"stored 'at' type: {type(at).__name__}, tzinfo={at.tzinfo}")
    iso = at.replace(tzinfo=timezone.utc).isoformat()
    assert datetime.fromisoformat(iso).tzinfo == timezone.utc
    assert iso.endswith("+00:00"), iso

    # Isolation: the sentinel must not leak into any real guild's view.
    other, _ = await audit.get_audit_entries(bot, 1, limit=10)
    assert all(d["guild_id"] == 1 for d in other), "guild scoping broken"
    print(f"guild scoping: querying another guild returned {len(other)} rows")

    # --- purge and confirm clean ------------------------------------------
    await audit.purge_guild_audit(bot, SENTINEL)
    left = await col.count_documents({"guild_id": SENTINEL})
    assert left == 0, left

    final_total = await col.count_documents({})
    print(f"rows after cleanup: {final_total} (was {existing_total})")
    assert final_total == existing_total, "left rows behind!"

    await mongo.close()
    print()
    print("PRODUCTION VERIFICATION PASSED - collection left exactly as found")


asyncio.run(main())
