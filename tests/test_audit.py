"""
Self-check for the audit log's storage layer and its JSON shape.

Run directly: python tests/test_audit.py

No Mongo required - the collection is stubbed with the subset of the motor API
audit.py actually uses. What's being checked here is the pagination arithmetic
(the limit+1 lookahead and the cursor hand-off), which is the part that breaks
silently, and that the serialised entry matches the contract the dashboard's
AuditEntry type expects.
"""

from __future__ import annotations

import asyncio
import sys
from datetime import datetime, timezone
from pathlib import Path

from bson import ObjectId

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.core.storage import audit  # noqa: E402


class FakeCursor:
    def __init__(self, docs):
        self._docs = docs

    def sort(self, key, direction):
        self._docs = sorted(self._docs, key=lambda d: d[key], reverse=direction < 0)
        return self

    def limit(self, n):
        self._docs = self._docs[:n]
        return self

    async def to_list(self, length=None):
        return self._docs[:length] if length else self._docs


class FakeCollection:
    def __init__(self):
        self.docs = []
        self.indexes = []
        self.fail_on_insert = False

    async def create_index(self, keys, **kw):
        self.indexes.append((keys, kw))

    async def insert_one(self, doc):
        if self.fail_on_insert:
            raise RuntimeError("mongo is down")
        doc.setdefault("_id", ObjectId())
        self.docs.append(doc)

    def find(self, query):
        out = []
        for d in self.docs:
            if d["guild_id"] != query["guild_id"]:
                continue
            clause = query.get("_id")
            if clause and not d["_id"] < clause["$lt"]:
                continue
            out.append(d)
        return FakeCursor(out)

    async def delete_many(self, query):
        before = len(self.docs)
        self.docs = [d for d in self.docs if d["guild_id"] != query["guild_id"]]
        return before - len(self.docs)


class FakeBot:
    def __init__(self):
        self.col = FakeCollection()
        self.mongo = self

    def collection(self, _name):
        return self.col

    def get_user(self, _uid):
        return None


async def main() -> None:
    bot = FakeBot()
    audit._col = lambda b: b.col  # noqa: SLF001

    # --- indexes -----------------------------------------------------------
    await audit.ensure_audit_indexes(bot)
    assert any("at" == k for k, _ in bot.col.indexes), bot.col.indexes
    ttl = [kw for k, kw in bot.col.indexes if k == "at"][0]
    assert ttl["expireAfterSeconds"] == 90 * 24 * 3600, ttl

    # --- recording ---------------------------------------------------------
    await audit.record_audit(
        bot, 1, setting="prefix", action="changed the prefix",
        actor_id=7, actor_name="maya", before="!", after="?", source="discord",
    )
    doc = bot.col.docs[0]
    assert doc["guild_id"] == 1 and doc["actor_name"] == "maya"
    assert doc["before"] == "!" and doc["after"] == "?"
    assert doc["source"] == "discord"
    assert isinstance(doc["at"], datetime) and doc["at"].tzinfo is not None

    # A recording failure must not propagate: the config write already landed.
    bot.col.fail_on_insert = True
    await audit.record_audit(bot, 1, setting="prefix", action="x")
    bot.col.fail_on_insert = False
    assert len(bot.col.docs) == 1, "failed insert should not have been stored"

    # --- pagination --------------------------------------------------------
    bot.col.docs.clear()
    for i in range(5):
        await audit.record_audit(bot, 1, setting="modules", action="disabled", detail=f"/cmd{i}")
    await audit.record_audit(bot, 2, setting="prefix", action="other guild")

    page1, cursor = await audit.get_audit_entries(bot, 1, limit=3)
    assert len(page1) == 3, len(page1)
    assert cursor is not None, "more rows remain, so a cursor is required"
    assert [d["detail"] for d in page1] == ["/cmd4", "/cmd3", "/cmd2"], "newest first"

    page2, cursor2 = await audit.get_audit_entries(bot, 1, limit=3, cursor=cursor)
    assert [d["detail"] for d in page2] == ["/cmd1", "/cmd0"], [d["detail"] for d in page2]
    assert cursor2 is None, "last page must not advertise another"

    seen = [d["_id"] for d in page1 + page2]
    assert len(set(seen)) == 5, "pages must not overlap or skip"

    # Exactly-full page: there is no next page, so no cursor.
    exact, exact_cursor = await audit.get_audit_entries(bot, 1, limit=5)
    assert len(exact) == 5 and exact_cursor is None

    # Guild scoping.
    other, _ = await audit.get_audit_entries(bot, 2, limit=10)
    assert len(other) == 1 and other[0]["action"] == "other guild"

    # Empty guild.
    empty, empty_cursor = await audit.get_audit_entries(bot, 999, limit=10)
    assert empty == [] and empty_cursor is None

    # Bad cursor is rejected, not silently ignored.
    try:
        await audit.get_audit_entries(bot, 1, limit=3, cursor="not-an-objectid")
    except ValueError:
        pass
    else:
        raise AssertionError("invalid cursor should raise ValueError")

    # --- purge -------------------------------------------------------------
    await audit.purge_guild_audit(bot, 1)
    left, _ = await audit.get_audit_entries(bot, 1, limit=10)
    assert left == []
    kept, _ = await audit.get_audit_entries(bot, 2, limit=10)
    assert len(kept) == 1, "purging one guild must not touch another"

    # --- serialised shape matches the dashboard's AuditEntry ---------------
    from src.core.web.dashboard import _audit_entry_json  # noqa: PLC0415

    raw = {
        "_id": ObjectId(),
        "at": datetime(2026, 9, 20, 12, 0, 0),  # naive, as Mongo returns it
        "actor_id": 7,
        "actor_name": "maya",
        "setting": "log",
        "action": "routed",
        "detail": "Member Ban to #mod-logs",
        "before": "Not logged",
        "after": "#mod-logs",
        "source": "dashboard",
    }
    js = _audit_entry_json(bot, raw)
    assert set(js) == {
        "id", "at", "actor", "setting", "action", "detail", "before", "after", "source",
    }, sorted(js)
    assert js["at"].endswith("+00:00"), f"browser needs an offset, got {js['at']}"
    assert datetime.fromisoformat(js["at"]).tzinfo == timezone.utc
    assert js["actor"] == {"id": "7", "username": "maya", "avatar_url": None}
    assert isinstance(js["id"], str)

    # A change Tether made itself has no actor.
    js_system = _audit_entry_json(bot, {**raw, "actor_id": None, "actor_name": None})
    assert js_system["actor"] is None

    print("audit: all checks passed")


if __name__ == "__main__":
    asyncio.run(main())
