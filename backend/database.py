"""Database connectivity and query abstraction for MySQL and SQLite."""

from __future__ import annotations

import os
import sqlite3
import time
from contextlib import contextmanager
from typing import Any, Generator

import pymysql
import pymysql.cursors

SEED_CHANGES = [
    (
        101,
        "CR-2026-101",
        "Zero-Downtime Auth Token Rotation",
        "Auth Service",
        "Rahul",
        "Production",
        "High",
        "2026-12-18 01:00 UTC",
        "Revert JWT signing key alias and drain pods.",
        "Approved",
    ),
    (
        102,
        "CR-2026-102",
        "TLS 1.3 Gateway Policy Upgrade",
        "API Gateway",
        "Priya",
        "Production",
        "Medium",
        "2026-12-19 03:00 UTC",
        "Restore previous Nginx ingress TLS configmap.",
        "Pending CAB",
    ),
    (
        103,
        "CR-2026-103",
        "Read-Replica Failover Tuning",
        "Database Cluster",
        "Arjun",
        "Staging",
        "Low",
        "2026-12-20 04:00 UTC",
        "Reset replica lag threshold parameter group.",
        "Pending CAB",
    ),
]


def get_db_backend() -> str:
    """Return configured database backend ('mysql' or 'sqlite')."""
    return os.environ.get("DB_BACKEND", "mysql").strip().lower()


def _sqlite_path() -> str:
    return os.environ.get("SQLITE_PATH", "cab_test.db")


def init_sqlite_schema(conn: sqlite3.Connection) -> None:
    """Initialize CAB tables and seed records in SQLite."""
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS change_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cr_number TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL,
            service_name TEXT NOT NULL,
            owner TEXT NOT NULL,
            environment TEXT NOT NULL,
            risk_level TEXT NOT NULL,
            release_window TEXT NOT NULL,
            rollback_plan TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending CAB',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS cab_reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            change_id INTEGER NOT NULL,
            reviewer TEXT NOT NULL,
            decision TEXT NOT NULL,
            comments TEXT,
            reviewed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(change_id) REFERENCES change_requests(id) ON DELETE CASCADE
        );
        """
    )
    cursor = conn.execute("SELECT COUNT(*) AS cnt FROM change_requests")
    if cursor.fetchone()["cnt"] == 0:
        conn.executemany(
            """
            INSERT INTO change_requests
                (id, cr_number, title, service_name, owner, environment, risk_level, release_window, rollback_plan, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            SEED_CHANGES,
        )
        conn.execute(
            "INSERT INTO cab_reviews (change_id, reviewer, decision, comments) VALUES (?, ?, ?, ?)",
            (101, "CAB Chair", "Approved", "Rollback drill verified in staging."),
        )
    conn.commit()


def _connect_mysql_with_retry(retries: int = 5, delay: float = 1.5) -> pymysql.Connection:
    """Connect to MySQL with startup retry handling."""
    last_error: Exception | None = None
    for _ in range(retries):
        try:
            return pymysql.connect(
                host=os.environ.get("DB_HOST", "localhost"),
                port=int(os.environ.get("DB_PORT", "3306")),
                user=os.environ.get("DB_USER", "root"),
                password=os.environ.get("DB_PASSWORD", "rootpassword"),
                database=os.environ.get("DB_NAME", "cab_governance_db"),
                cursorclass=pymysql.cursors.DictCursor,
                autocommit=False,
            )
        except pymysql.MySQLError as exc:
            last_error = exc
            time.sleep(delay)
    raise RuntimeError(f"Unable to connect to MySQL database: {last_error}")


@contextmanager
def get_db_connection() -> Generator[Any, None, None]:
    """Yield a database connection for the configured backend."""
    backend = get_db_backend()
    if backend == "sqlite":
        conn = sqlite3.connect(_sqlite_path())
        conn.row_factory = sqlite3.Row
        init_sqlite_schema(conn)
        try:
            yield conn
        finally:
            conn.close()
    else:
        conn = _connect_mysql_with_retry()
        try:
            yield conn
        finally:
            conn.close()


def format_query(query: str) -> str:
    """Adapt '%s' MySQL placeholders to '?' when running on SQLite."""
    if get_db_backend() == "sqlite":
        return query.replace("%s", "?")
    return query


def execute_fetchall(conn: Any, query: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    """Execute a SELECT query and return rows as dictionaries."""
    sql = format_query(query)
    if get_db_backend() == "sqlite":
        rows = conn.execute(sql, params).fetchall()
        return [dict(row) for row in rows]
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return list(cur.fetchall())


def execute_fetchone(conn: Any, query: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
    """Execute a SELECT query and return a single row as a dictionary."""
    sql = format_query(query)
    if get_db_backend() == "sqlite":
        row = conn.execute(sql, params).fetchone()
        return dict(row) if row is not None else None
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchone()


def execute_write(conn: Any, query: str, params: tuple[Any, ...] = ()) -> int:
    """Execute an INSERT/UPDATE/DELETE statement and return lastrowid or rowcount."""
    sql = format_query(query)
    if get_db_backend() == "sqlite":
        cur = conn.execute(sql, params)
        conn.commit()
        return cur.lastrowid if sql.lstrip().upper().startswith("INSERT") else cur.rowcount
    with conn.cursor() as cur:
        cur.execute(sql, params)
        conn.commit()
        return cur.lastrowid if sql.lstrip().upper().startswith("INSERT") else cur.rowcount
