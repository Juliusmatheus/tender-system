import os
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from pymongo import MongoClient


_client: Optional[MongoClient] = None


def _get_collection():
    global _client
    mongo_uri = os.getenv("MONGO_URI")
    mongo_db = os.getenv("MONGO_DB", "ntop")
    if not mongo_uri:
        return None
    if _client is None:
        _client = MongoClient(mongo_uri)
    return _client[mongo_db]["audit_logs"]


def audit_log(event: str, actor_id: Optional[int], meta: Optional[Dict[str, Any]] = None) -> None:
    """
    Write an audit log record into MongoDB (if configured).
    Safe to call even when Mongo is not configured.
    """
    col = _get_collection()
    if col is None:
        return
    doc = {
        "event": event,
        "actor_id": actor_id,
        "meta": meta or {},
        "ts": datetime.now(timezone.utc),
    }
    col.insert_one(doc)


