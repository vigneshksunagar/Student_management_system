"""Database connectivity and query abstraction for MySQL and SQLite."""

from __future__ import annotations

import os
import sqlite3
import time
from contextlib import contextmanager
from typing import Any, Generator

import pymysql
import pymysql.cursors


def get_db_backend() -> str:
    """Return configured database backend ('mysql' or 'sqlite')."""
    return os.environ.get("DB_BACKEND", "mysql").strip().lower()


def _sqlite_path() -> str:
    return os.environ.get("SQLITE_PATH", "students_test.db")


def init_sqlite_schema(conn: sqlite3.Connection) -> None:
    """Initialize tables and default seed records in SQLite."""
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usn TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            department TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            attendance_date TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('Present', 'Absent')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(student_id, attendance_date),
            FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
        );
        """
    )
    cursor = conn.execute("SELECT COUNT(*) AS cnt FROM students")
    if cursor.fetchone()["cnt"] == 0:
        conn.executemany(
            "INSERT INTO students (id, usn, name, department, email) VALUES (?, ?, ?, ?, ?)",
            [
                (101, "1MS21CS101", "Rahul", "CSE", "rahul@college.edu"),
                (102, "1MS21EC102", "Priya", "ECE", "priya@college.edu"),
                (103, "1MS21IS103", "Arjun", "ISE", "arjun@college.edu"),
            ],
        )
    conn.commit()


def _connect_mysql_with_retry(retries: int = 5, delay: float = 1.5) -> pymysql.Connection:
    """Connect to MySQL with simple startup retry handling."""
    last_error: Exception | None = None
    for _ in range(retries):
        try:
            return pymysql.connect(
                host=os.environ.get("DB_HOST", "localhost"),
                port=int(os.environ.get("DB_PORT", "3306")),
                user=os.environ.get("DB_USER", "root"),
                password=os.environ.get("DB_PASSWORD", "rootpassword"),
                database=os.environ.get("DB_NAME", "student_db"),
                cursorclass=pymysql.cursors.DictCursor,
                autocommit=False,
            )
        except pymysql.MySQLError as exc:
            last_error = exc
            time.sleep(delay)
    raise RuntimeError(f"Unable to connect to MySQL database: {last_error}")


def init_mysql_schema() -> None:
    """Ensure MySQL tables exist when running outside Docker init."""
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS students (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    usn VARCHAR(32) NOT NULL UNIQUE,
                    name VARCHAR(120) NOT NULL,
                    department VARCHAR(64) NOT NULL,
                    email VARCHAR(160) NOT NULL UNIQUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS attendance (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    student_id INT NOT NULL,
                    attendance_date DATE NOT NULL,
                    status ENUM('Present', 'Absent') NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE KEY unique_student_date (student_id, attendance_date),
                    CONSTRAINT fk_attendance_student
                        FOREIGN KEY (student_id) REFERENCES students(id)
                        ON DELETE CASCADE
                )
                """
            )
        conn.commit()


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
