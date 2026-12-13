"""Flask REST API for the Student and Attendance Management System."""

from __future__ import annotations

import os
import re
import sqlite3
from datetime import date, datetime
from typing import Any

import pymysql
from flask import Blueprint, Flask, jsonify, request
from flask_cors import CORS

from database import (
    execute_fetchall,
    execute_fetchone,
    execute_write,
    get_db_backend,
    get_db_connection,
)

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
VALID_STATUSES = {"Present", "Absent"}
STUDENT_NOT_FOUND = "Student {} not found."

api_bp = Blueprint("api", __name__, url_prefix="/api")


def _serialize_row(row: dict[str, Any]) -> dict[str, Any]:
    """Convert date/datetime objects to ISO strings for JSON responses."""
    return {
        key: value.isoformat() if isinstance(value, (date, datetime)) else value
        for key, value in row.items()
    }


def _validate_student_payload(data: dict[str, Any], partial: bool = False) -> str | None:
    """Validate incoming student JSON payload; return an error message or None."""
    required = ("usn", "name", "department", "email")
    if not partial:
        for field in required:
            if not str(data.get(field, "")).strip():
                return f"Field '{field}' is required."

    if "email" in data and data["email"] is not None:
        if not EMAIL_REGEX.match(str(data["email"]).strip()):
            return "Invalid email address format."

    for field in required:
        if field in data and data[field] is not None and not str(data[field]).strip():
            return f"Field '{field}' cannot be empty."

    return None


def _compute_percentage(present: int, total: int) -> float:
    """Return rounded attendance percentage (0.0 - 100.0)."""
    if total <= 0:
        return 0.0
    return round((present / total) * 100.0, 2)


def _fetch_student_with_stats(conn: Any, student_id: int) -> dict[str, Any] | None:
    """Fetch a single student record enriched with attendance statistics."""
    student = execute_fetchone(
        conn,
        "SELECT id, usn, name, department, email, created_at FROM students WHERE id = %s",
        (student_id,),
    )
    if not student:
        return None

    stats = execute_fetchone(
        conn,
        """
        SELECT
            COUNT(*) AS total_classes,
            SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END) AS present_classes,
            SUM(CASE WHEN status = 'Absent' THEN 1 ELSE 0 END) AS absent_classes
        FROM attendance
        WHERE student_id = %s
        """,
        (student_id,),
    )
    total = int(stats["total_classes"] or 0) if stats else 0
    present = int(stats["present_classes"] or 0) if stats else 0
    absent = int(stats["absent_classes"] or 0) if stats else 0

    record = _serialize_row(student)
    record["total_classes"] = total
    record["present_classes"] = present
    record["absent_classes"] = absent
    record["attendance_percentage"] = _compute_percentage(present, total)
    return record


@api_bp.get("/health")
def health_check() -> tuple[Any, int]:
    return jsonify({"status": "healthy", "database": get_db_backend()}), 200


@api_bp.get("/students")
def list_students() -> tuple[Any, int]:
    with get_db_connection() as conn:
        rows = execute_fetchall(
            conn,
            """
            SELECT
                s.id,
                s.usn,
                s.name,
                s.department,
                s.email,
                s.created_at,
                COUNT(a.id) AS total_classes,
                COALESCE(SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END), 0) AS present_classes,
                COALESCE(SUM(CASE WHEN a.status = 'Absent' THEN 1 ELSE 0 END), 0) AS absent_classes
            FROM students s
            LEFT JOIN attendance a ON a.student_id = s.id
            GROUP BY s.id, s.usn, s.name, s.department, s.email, s.created_at
            ORDER BY s.id ASC
            """,
        )
    students = []
    for row in rows:
        item = _serialize_row(row)
        total = int(item.get("total_classes") or 0)
        present = int(item.get("present_classes") or 0)
        item["total_classes"] = total
        item["present_classes"] = present
        item["absent_classes"] = int(item.get("absent_classes") or 0)
        item["attendance_percentage"] = _compute_percentage(present, total)
        students.append(item)
    return jsonify({"students": students, "count": len(students)}), 200


@api_bp.get("/students/<int:student_id>")
def get_student(student_id: int) -> tuple[Any, int]:
    with get_db_connection() as conn:
        student = _fetch_student_with_stats(conn, student_id)
    if not student:
        return jsonify({"error": STUDENT_NOT_FOUND.format(student_id)}), 404
    return jsonify(student), 200


@api_bp.post("/students")
def create_student() -> tuple[Any, int]:
    data = request.get_json(silent=True) or {}
    error = _validate_student_payload(data, partial=False)
    if error:
        return jsonify({"error": error}), 400

    usn = str(data["usn"]).strip().upper()
    name = str(data["name"]).strip()
    department = str(data["department"]).strip().upper()
    email = str(data["email"]).strip().lower()
    explicit_id = data.get("id")

    try:
        with get_db_connection() as conn:
            if explicit_id is not None:
                student_id = int(explicit_id)
                execute_write(
                    conn,
                    "INSERT INTO students (id, usn, name, department, email) VALUES (%s, %s, %s, %s, %s)",
                    (student_id, usn, name, department, email),
                )
            else:
                student_id = execute_write(
                    conn,
                    "INSERT INTO students (usn, name, department, email) VALUES (%s, %s, %s, %s)",
                    (usn, name, department, email),
                )
            created = _fetch_student_with_stats(conn, student_id)
    except (pymysql.IntegrityError, sqlite3.IntegrityError):
        return jsonify({"error": "A student with that ID, USN, or email already exists."}), 409

    return jsonify(created), 201


@api_bp.put("/students/<int:student_id>")
def update_student(student_id: int) -> tuple[Any, int]:
    data = request.get_json(silent=True) or {}
    if not data:
        return jsonify({"error": "Request body is required."}), 400

    error = _validate_student_payload(data, partial=True)
    if error:
        return jsonify({"error": error}), 400

    with get_db_connection() as conn:
        existing = execute_fetchone(
            conn,
            "SELECT id, usn, name, department, email FROM students WHERE id = %s",
            (student_id,),
        )
        if not existing:
            return jsonify({"error": STUDENT_NOT_FOUND.format(student_id)}), 404

        usn = str(data.get("usn", existing["usn"])).strip().upper()
        name = str(data.get("name", existing["name"])).strip()
        department = str(data.get("department", existing["department"])).strip().upper()
        email = str(data.get("email", existing["email"])).strip().lower()

        try:
            execute_write(
                conn,
                """
                UPDATE students
                SET usn = %s, name = %s, department = %s, email = %s
                WHERE id = %s
                """,
                (usn, name, department, email, student_id),
            )
        except (pymysql.IntegrityError, sqlite3.IntegrityError):
            return jsonify({"error": "USN or email conflicts with another student."}), 409

        updated = _fetch_student_with_stats(conn, student_id)

    return jsonify(updated), 200


@api_bp.delete("/students/<int:student_id>")
def delete_student(student_id: int) -> tuple[Any, int]:
    with get_db_connection() as conn:
        existing = execute_fetchone(
            conn, "SELECT id FROM students WHERE id = %s", (student_id,)
        )
        if not existing:
            return jsonify({"error": STUDENT_NOT_FOUND.format(student_id)}), 404
        execute_write(conn, "DELETE FROM students WHERE id = %s", (student_id,))
    return jsonify({"message": f"Student {student_id} deleted successfully."}), 200


@api_bp.post("/attendance")
def mark_attendance() -> tuple[Any, int]:
    data = request.get_json(silent=True) or {}
    student_id = data.get("student_id")
    status = str(data.get("status", "")).strip().capitalize()
    attendance_date = str(data.get("date") or date.today().isoformat()).strip()

    if student_id is None:
        return jsonify({"error": "Field 'student_id' is required."}), 400
    if status not in VALID_STATUSES:
        return jsonify({"error": "Field 'status' must be 'Present' or 'Absent'."}), 400
    try:
        datetime.strptime(attendance_date, "%Y-%m-%d")
    except ValueError:
        return jsonify({"error": "Field 'date' must use YYYY-MM-DD format."}), 400

    with get_db_connection() as conn:
        student = execute_fetchone(
            conn, "SELECT id, usn, name, department FROM students WHERE id = %s", (int(student_id),)
        )
        if not student:
            return jsonify({"error": STUDENT_NOT_FOUND.format(student_id)}), 404

        existing = execute_fetchone(
            conn,
            "SELECT id FROM attendance WHERE student_id = %s AND attendance_date = %s",
            (int(student_id), attendance_date),
        )
        if existing:
            execute_write(
                conn,
                "UPDATE attendance SET status = %s WHERE id = %s",
                (status, existing["id"]),
            )
        else:
            execute_write(
                conn,
                "INSERT INTO attendance (student_id, attendance_date, status) VALUES (%s, %s, %s)",
                (int(student_id), attendance_date, status),
            )

        updated_student = _fetch_student_with_stats(conn, int(student_id))

    return (
        jsonify(
            {
                "message": "Attendance recorded successfully.",
                "attendance": {
                    "student_id": int(student_id),
                    "date": attendance_date,
                    "status": status,
                },
                "student": updated_student,
            }
        ),
        200,
    )


@api_bp.get("/attendance")
def list_attendance() -> tuple[Any, int]:
    filter_date = request.args.get("date")
    filter_student_id = request.args.get("student_id")

    clauses = []
    params: list[Any] = []
    if filter_date:
        clauses.append("a.attendance_date = %s")
        params.append(filter_date)
    if filter_student_id:
        clauses.append("a.student_id = %s")
        params.append(int(filter_student_id))

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    with get_db_connection() as conn:
        rows = execute_fetchall(
            conn,
            f"""
            SELECT
                a.id,
                a.student_id,
                s.usn,
                s.name,
                s.department,
                a.attendance_date,
                a.status
            FROM attendance a
            JOIN students s ON s.id = a.student_id
            {where_sql}
            ORDER BY a.attendance_date DESC, s.id ASC
            """,
            tuple(params),
        )

    return jsonify({"records": [_serialize_row(r) for r in rows]}), 200


@api_bp.get("/dashboard")
def dashboard_summary() -> tuple[Any, int]:
    target_date = request.args.get("date") or date.today().isoformat()
    with get_db_connection() as conn:
        total_row = execute_fetchone(conn, "SELECT COUNT(*) AS total_students FROM students")
        today_row = execute_fetchone(
            conn,
            """
            SELECT
                COALESCE(SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END), 0) AS present_today,
                COALESCE(SUM(CASE WHEN status = 'Absent' THEN 1 ELSE 0 END), 0) AS absent_today
            FROM attendance
            WHERE attendance_date = %s
            """,
            (target_date,),
        )
        overall_row = execute_fetchone(
            conn,
            """
            SELECT
                COUNT(*) AS total_marks,
                COALESCE(SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END), 0) AS total_present
            FROM attendance
            """,
        )

    total_students = int(total_row["total_students"] or 0) if total_row else 0
    present_today = int(today_row["present_today"] or 0) if today_row else 0
    absent_today = int(today_row["absent_today"] or 0) if today_row else 0
    total_marks = int(overall_row["total_marks"] or 0) if overall_row else 0
    total_present = int(overall_row["total_present"] or 0) if overall_row else 0

    return (
        jsonify(
            {
                "date": target_date,
                "total_students": total_students,
                "present_today": present_today,
                "absent_today": absent_today,
                "unmarked_today": max(total_students - (present_today + absent_today), 0),
                "overall_attendance_percentage": _compute_percentage(total_present, total_marks),
            }
        ),
        200,
    )


def create_app() -> Flask:
    """Application factory for the Student Management API."""
    flask_app = Flask(__name__)
    allowed_origins = [
        origin.strip()
        for origin in os.environ.get(
            "CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
        ).split(",")
        if origin.strip()
    ]
    CORS(flask_app, resources={r"/api/*": {"origins": allowed_origins}})
    flask_app.register_blueprint(api_bp)
    return flask_app


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
