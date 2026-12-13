"""Automated pytest suite for the Student and Attendance Management API."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app


@pytest.fixture()
def client(tmp_path: Path):
    """Create a Flask test client backed by an isolated temporary SQLite database."""
    db_file = tmp_path / "test_students.db"
    os.environ["DB_BACKEND"] = "sqlite"
    os.environ["SQLITE_PATH"] = str(db_file)
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def test_health_endpoint(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    payload = res.get_json()
    assert payload["status"] == "healthy"
    assert payload["database"] == "sqlite"


def test_list_seeded_students(client):
    res = client.get("/api/students")
    assert res.status_code == 200
    payload = res.get_json()
    assert payload["count"] == 3
    names = [s["name"] for s in payload["students"]]
    assert names == ["Rahul", "Priya", "Arjun"]


def test_student_crud_lifecycle(client):
    # Create Ajay
    create_res = client.post(
        "/api/students",
        json={
            "usn": "1MS21CS104",
            "name": "Ajay",
            "department": "CSE",
            "email": "ajay@college.edu",
        },
    )
    assert create_res.status_code == 201
    created = create_res.get_json()
    student_id = created["id"]
    assert created["name"] == "Ajay"
    assert created["department"] == "CSE"

    # Duplicate USN returns 409
    dup_res = client.post(
        "/api/students",
        json={
            "usn": "1MS21CS104",
            "name": "Ajay Clone",
            "department": "ECE",
            "email": "ajay2@college.edu",
        },
    )
    assert dup_res.status_code == 409

    # Update department
    update_res = client.put(
        f"/api/students/{student_id}",
        json={"department": "AI&ML"},
    )
    assert update_res.status_code == 200
    assert update_res.get_json()["department"] == "AI&ML"

    # Fetch single student
    get_res = client.get(f"/api/students/{student_id}")
    assert get_res.status_code == 200
    assert get_res.get_json()["usn"] == "1MS21CS104"

    # Delete student
    del_res = client.delete(f"/api/students/{student_id}")
    assert del_res.status_code == 200

    missing_res = client.get(f"/api/students/{student_id}")
    assert missing_res.status_code == 404


def test_student_validation_errors(client):
    bad_payload = client.post(
        "/api/students",
        json={"usn": "1MS21CS999", "name": "Invalid", "department": "CSE", "email": "not-an-email"},
    )
    assert bad_payload.status_code == 400

    missing_field = client.post(
        "/api/students",
        json={"usn": "1MS21CS999", "name": "Missing"},
    )
    assert missing_field.status_code == 400


def test_attendance_marking_and_percentage(client):
    # Mark Rahul (id=101) Present on day 1, Absent on day 2
    res1 = client.post(
        "/api/attendance",
        json={"student_id": 101, "date": "2026-12-10", "status": "Present"},
    )
    assert res1.status_code == 200
    assert res1.get_json()["student"]["attendance_percentage"] == 100.0

    res2 = client.post(
        "/api/attendance",
        json={"student_id": 101, "date": "2026-12-11", "status": "Absent"},
    )
    assert res2.status_code == 200
    student_stats = res2.get_json()["student"]
    assert student_stats["total_classes"] == 2
    assert student_stats["present_classes"] == 1
    assert student_stats["absent_classes"] == 1
    assert student_stats["attendance_percentage"] == 50.0

    # Upsert day 2 from Absent -> Present
    res3 = client.post(
        "/api/attendance",
        json={"student_id": 101, "date": "2026-12-11", "status": "Present"},
    )
    assert res3.status_code == 200
    assert res3.get_json()["student"]["attendance_percentage"] == 100.0

    # Filter attendance records
    list_res = client.get("/api/attendance?student_id=101")
    assert list_res.status_code == 200
    assert len(list_res.get_json()["records"]) == 2


def test_dashboard_summary(client):
    client.post("/api/attendance", json={"student_id": 101, "date": "2026-12-13", "status": "Present"})
    client.post("/api/attendance", json={"student_id": 102, "date": "2026-12-13", "status": "Absent"})

    dash_res = client.get("/api/dashboard?date=2026-12-13")
    assert dash_res.status_code == 200
    dash = dash_res.get_json()
    assert dash["total_students"] == 3
    assert dash["present_today"] == 1
    assert dash["absent_today"] == 1
    assert dash["unmarked_today"] == 1
    assert dash["overall_attendance_percentage"] == 50.0


def test_not_found_and_attendance_validation(client):
    assert client.put("/api/students/9999", json={"department": "CSE"}).status_code == 404
    assert client.delete("/api/students/9999").status_code == 404
    assert (
        client.post(
            "/api/attendance",
            json={"student_id": 9999, "date": "2026-12-13", "status": "Present"},
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/attendance",
            json={"student_id": 101, "date": "bad-date", "status": "Present"},
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/api/attendance",
            json={"student_id": 101, "date": "2026-12-13", "status": "Late"},
        ).status_code
        == 400
    )

