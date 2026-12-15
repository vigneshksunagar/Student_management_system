"""MongoDB connectivity and helper operations using PyMongo (with mongomock for tests)."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any

import mongomock
from pymongo import ASCENDING, MongoClient, ReturnDocument
from werkzeug.security import generate_password_hash

_MOCK_CLIENT: mongomock.MongoClient | None = None
_REAL_CLIENT: MongoClient | None = None

SEED_CHANGES = [
    {
        "id": 101,
        "cr_number": "CR-2026-101",
        "title": "Zero-Downtime Auth Token Rotation",
        "service_name": "Auth Service",
        "owner": "Rahul",
        "submitted_by": "rahul",
        "environment": "Production",
        "risk_level": "High",
        "release_window": "2026-12-18 01:00 UTC",
        "rollback_plan": "Revert JWT signing key alias and drain pods.",
        "status": "Approved",
    },
    {
        "id": 102,
        "cr_number": "CR-2026-102",
        "title": "TLS 1.3 Gateway Policy Upgrade",
        "service_name": "API Gateway",
        "owner": "Priya",
        "submitted_by": "priya",
        "environment": "Production",
        "risk_level": "Medium",
        "release_window": "2026-12-19 03:00 UTC",
        "rollback_plan": "Restore previous Nginx ingress TLS configmap.",
        "status": "Pending CAB",
    },
    {
        "id": 103,
        "cr_number": "CR-2026-103",
        "title": "Read-Replica Failover Tuning",
        "service_name": "Database Cluster",
        "owner": "Arjun",
        "submitted_by": "rahul",
        "environment": "Staging",
        "risk_level": "Low",
        "release_window": "2026-12-20 04:00 UTC",
        "rollback_plan": "Reset replica lag threshold parameter group.",
        "status": "Pending CAB",
    },
]

DEMO_USERS = [
    ("rahul", "Rahul (Engineering)", "employee", "EMP_SEED_CRED", "emp123"),
    ("priya", "Priya (Platform)", "employee", "EMP_SEED_CRED", "emp123"),
    ("cabchair", "CAB Chair", "cab", "CAB_SEED_CRED", "cab123"),
    ("secops", "SecOps Lead", "cab", "CAB_SEED_CRED", "cab123"),
]


def get_db_backend() -> str:
    """Return configured database backend ('mongodb' or 'mongomock')."""
    return os.environ.get("DB_BACKEND", "mongodb").strip().lower()


def reset_mock_db() -> None:
    """Reset the in-memory mongomock client for isolated unit tests."""
    global _MOCK_CLIENT
    _MOCK_CLIENT = mongomock.MongoClient()


def _get_client() -> Any:
    """Return a PyMongo or mongomock client instance."""
    global _MOCK_CLIENT, _REAL_CLIENT
    if get_db_backend() == "mongomock":
        if _MOCK_CLIENT is None:
            _MOCK_CLIENT = mongomock.MongoClient()
        return _MOCK_CLIENT

    if _REAL_CLIENT is None:
        mongo_uri = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
        _REAL_CLIENT = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
    return _REAL_CLIENT


def _ensure_initialized(db: Any) -> None:
    """Create unique indexes and seed sample users and Change Requests if missing."""
    db.change_requests.create_index([("cr_number", ASCENDING)], unique=True)
    db.change_requests.create_index([("id", ASCENDING)], unique=True)
    db.users.create_index([("username", ASCENDING)], unique=True)

    if db.users.count_documents({}) == 0:
        user_docs = [
            {
                "username": uname,
                "name": display_name,
                "role": role,
                "password_hash": generate_password_hash(os.environ.get(env_key, fallback)),
            }
            for uname, display_name, role, env_key, fallback in DEMO_USERS
        ]
        db.users.insert_many(user_docs)

    if db.change_requests.count_documents({}) == 0:
        now = datetime.now(timezone.utc)
        docs = [{**item, "created_at": now} for item in SEED_CHANGES]
        db.change_requests.insert_many(docs)
        db.cab_reviews.insert_one(
            {
                "id": 1,
                "change_id": 101,
                "reviewer": "CAB Chair",
                "decision": "Approved",
                "comments": "Rollback drill verified in staging.",
                "reviewed_at": now,
            }
        )
        db.counters.update_one(
            {"_id": "change_requests"},
            {"$set": {"seq": 103}},
            upsert=True,
        )
        db.counters.update_one(
            {"_id": "cab_reviews"},
            {"$set": {"seq": 1}},
            upsert=True,
        )


def get_db() -> Any:
    """Return initialized MongoDB database handle."""
    db_name = os.environ.get("MONGO_DB", "cab_governance_db")
    db = _get_client()[db_name]
    _ensure_initialized(db)
    return db


def get_next_sequence(db: Any, name: str, start_at: int = 1) -> int:
    """Atomically increment and return an integer ID sequence for a collection."""
    doc = db.counters.find_one_and_update(
        {"_id": name},
        {"$inc": {"seq": 1}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    if doc and doc.get("seq", 0) >= start_at:
        return int(doc["seq"])
    db.counters.update_one({"_id": name}, {"$set": {"seq": start_at}}, upsert=True)
    return start_at
